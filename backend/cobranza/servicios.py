"""Casos de uso de cuotas, ajustes, pagos y deuda. Usa las reglas puras de calculos.py."""

from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce

from cobranza.calculos import ajustar_importe, estado_cuota, meses_completos_atraso, mora, vencimiento
from cobranza.models import Cuota, EjecucionTarea, Pago, PagoCuota
from contratos.models import AjusteContrato, Contrato

CERO = Decimal("0")


class OperacionDuplicada(Exception):
    """El número de operación ya fue reportado (RN-09)."""


class PagoInvalido(ValueError):
    """El pago no cumple las reglas para registrarse o cambiar de estado."""


def tasa_mora() -> Decimal:
    """Interés mensual de mora configurado por la inmobiliaria (RN-04)."""
    return Decimal(str(settings.MORA_TASA_MENSUAL))


def importe_vigente(contrato: Contrato, fecha: date):
    """Importe que corresponde en una fecha: el del último ajuste vigente, o la cuota inicial."""
    ajuste = contrato.ajustes.filter(fecha_vigencia__lte=fecha).order_by("-fecha_vigencia").first()
    return ajuste.importe_nuevo if ajuste else contrato.cuota_inicial


def registrar_ajuste(contrato: Contrato, fecha_vigencia: date) -> AjusteContrato:
    """Crea un ajuste nuevo con el porcentaje del contrato (RN-05). No modifica ajustes anteriores."""
    anterior = importe_vigente(contrato, fecha_vigencia)
    nuevo = ajustar_importe(anterior, contrato.porcentaje_ajuste)
    return AjusteContrato.objects.create(
        contrato=contrato,
        fecha_vigencia=fecha_vigencia,
        importe_anterior=anterior,
        importe_nuevo=nuevo,
        porcentaje=contrato.porcentaje_ajuste,
    )


def generar_cuotas_periodo(anio: int, mes: int) -> int:
    """Genera una cuota por contrato vigente en el período. Repetible: no duplica (RN-02)."""
    inicio = date(anio, mes, 1)
    fin = date(anio, mes, monthrange(anio, mes)[1])
    creadas = 0
    vigentes = Contrato.objects.filter(fecha_inicio__lte=fin, fecha_fin__gte=inicio)
    for contrato in vigentes:
        _, creada = Cuota.objects.get_or_create(
            contrato=contrato,
            anio=anio,
            mes=mes,
            defaults={
                "importe": importe_vigente(contrato, inicio),
                "fecha_vencimiento": vencimiento(anio, mes, contrato.dia_vencimiento),
            },
        )
        if creada:
            creadas += 1
    return creadas


def con_pagado(cuotas):
    """Agrega a cada cuota el campo `pagado` (lo aplicado por pagos confirmados) en una sola consulta."""
    return cuotas.annotate(
        pagado=Coalesce(
            Sum("aplicaciones__importe", filter=Q(aplicaciones__pago__estado="confirmado")),
            Value(CERO),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        )
    )


def saldo_cuota(cuota: Cuota) -> Decimal:
    """Importe de la cuota menos lo aplicado por pagos confirmados."""
    aplicado = PagoCuota.objects.filter(cuota=cuota, pago__estado="confirmado").aggregate(
        total=Sum("importe")
    )["total"] or CERO
    return cuota.importe - aplicado


def _validar_importe(importe: Decimal) -> None:
    if importe is None or importe <= 0:
        raise PagoInvalido("El importe debe ser mayor que cero.")


def _aplicar(pago: Pago) -> None:
    """Imputa el pago a las cuotas con saldo, de la más antigua a la más reciente (RN-03)."""
    restante = pago.importe
    for cuota in con_pagado(Cuota.objects.filter(contrato=pago.contrato)).order_by("anio", "mes"):
        if restante <= 0:
            break
        saldo = cuota.importe - cuota.pagado
        if saldo <= 0:
            continue
        monto = min(saldo, restante)
        PagoCuota.objects.create(pago=pago, cuota=cuota, importe=monto)
        restante -= monto
    pago.excedente = max(restante, CERO)
    pago.estado = "confirmado"
    pago.save(update_fields=["excedente", "estado"])


def _bloquear(pago: Pago) -> Pago:
    """Relee el pago con bloqueo de fila: dos confirmaciones simultáneas no lo aplican dos veces."""
    return Pago.objects.select_for_update().get(pk=pago.pk)


def _sincronizar(pago: Pago, actual: Pago) -> None:
    pago.estado = actual.estado
    pago.excedente = actual.excedente


def registrar_pago_efectivo(contrato, importe: Decimal, fecha: date) -> Pago:
    _validar_importe(importe)
    with transaction.atomic():
        pago = Pago.objects.create(contrato=contrato, medio="efectivo", importe=importe, fecha=fecha)
        _aplicar(pago)
    return pago


def reportar_transferencia(contrato, importe: Decimal, fecha: date, numero_operacion: str) -> Pago:
    """Reporta una transferencia. No cambia saldos hasta confirmarla (RN-12)."""
    _validar_importe(importe)
    if Pago.objects.filter(medio="transferencia", numero_operacion=numero_operacion).exists():
        raise OperacionDuplicada(numero_operacion)
    try:
        with transaction.atomic():
            return Pago.objects.create(
                contrato=contrato,
                medio="transferencia",
                numero_operacion=numero_operacion,
                importe=importe,
                fecha=fecha,
                estado="reportado",
            )
    except IntegrityError as error:
        raise OperacionDuplicada(numero_operacion) from error


def confirmar_pago(pago: Pago) -> None:
    with transaction.atomic():
        actual = _bloquear(pago)
        if actual.estado != "reportado":
            raise PagoInvalido("Solo se confirma un pago reportado.")
        _aplicar(actual)
    _sincronizar(pago, actual)


def rechazar_pago(pago: Pago) -> None:
    with transaction.atomic():
        actual = _bloquear(pago)
        if actual.estado != "reportado":
            raise PagoInvalido("Solo se rechaza un pago reportado.")
        actual.estado = "rechazado"
        actual.save(update_fields=["estado"])
    _sincronizar(pago, actual)


def anular_pago(pago: Pago) -> None:
    """Anula sin borrar (RF-16). Deja de contar en saldos porque solo cuentan los confirmados."""
    with transaction.atomic():
        actual = _bloquear(pago)
        if actual.estado != "confirmado":
            raise PagoInvalido("Solo se anula un pago confirmado.")
        actual.estado = "anulado"
        actual.save(update_fields=["estado"])
    _sincronizar(pago, actual)


def mora_cuota(saldo: Decimal, vencimiento_cuota: date, fecha_proceso: date, tasa_mensual: Decimal) -> Decimal:
    """Mora de una cuota con saldo abierto, por meses completos de atraso (RN-04, PA-08)."""
    if saldo <= 0:
        return CERO
    return mora(saldo, tasa_mensual, meses_completos_atraso(vencimiento_cuota, fecha_proceso))


def desglose_deuda(contratos, fecha_proceso: date, tasa_mensual: Decimal) -> dict:
    """Capital adeudado, mora, saldo a favor y total neto de uno o varios contratos (RF-15)."""
    capital = CERO
    total_mora = CERO
    for cuota in con_pagado(Cuota.objects.filter(contrato__in=contratos)):
        saldo = cuota.importe - cuota.pagado
        if saldo > 0:
            capital += saldo
            total_mora += mora_cuota(saldo, cuota.fecha_vencimiento, fecha_proceso, tasa_mensual)
    saldo_favor = Pago.objects.filter(contrato__in=contratos, estado="confirmado").aggregate(
        total=Sum("excedente")
    )["total"] or CERO
    return {
        "capital": capital,
        "mora": total_mora,
        "saldo_favor": saldo_favor,
        "total": capital + total_mora - saldo_favor,
    }


def deuda_total(contrato, fecha_proceso: date, tasa_mensual: Decimal) -> Decimal:
    """Saldos abiertos + mora − saldo a favor (RF-15)."""
    return desglose_deuda([contrato], fecha_proceso, tasa_mensual)["total"]


def actualizar_estados(fecha_proceso: date) -> int:
    """Recalcula el estado de cada cuota a la fecha de proceso (RF-09, RF-14). Devuelve cuántas cambiaron."""
    cambiadas = 0
    for cuota in con_pagado(Cuota.objects.all()):
        nuevo = estado_cuota(cuota.importe, cuota.pagado, fecha_proceso, cuota.fecha_vencimiento)
        if nuevo != cuota.estado:
            cuota.estado = nuevo
            cuota.save(update_fields=["estado"])
            cambiadas += 1
    return cambiadas


def procesar_tarea_diaria(fecha_proceso: date) -> dict:
    """Tarea diaria: genera cuotas del mes y actualiza estados. Una sola ejecución por fecha (CA-T03)."""
    with transaction.atomic():
        _, creada = EjecucionTarea.objects.get_or_create(nombre="diaria", fecha=fecha_proceso)
        if not creada:
            return {"ya_ejecutada": True, "cuotas_creadas": 0, "estados_actualizados": 0}
        cuotas_creadas = generar_cuotas_periodo(fecha_proceso.year, fecha_proceso.month)
        estados = actualizar_estados(fecha_proceso)
    return {"ya_ejecutada": False, "cuotas_creadas": cuotas_creadas, "estados_actualizados": estados}
