"""Casos de uso de cuotas, ajustes, pagos y deuda. Usa las reglas puras de calculos.py."""

from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Sum

from cobranza.calculos import ajustar_importe, estado_cuota, meses_completos_atraso, mora, vencimiento
from cobranza.models import Cuota, EjecucionTarea, Pago, PagoCuota
from contratos.models import AjusteContrato, Contrato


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





class OperacionDuplicada(Exception):
    """El número de operación ya fue reportado (RN-09)."""


def saldo_cuota(cuota: Cuota) -> Decimal:
    """Importe de la cuota menos lo aplicado por pagos confirmados."""
    aplicado = PagoCuota.objects.filter(cuota=cuota, pago__estado="confirmado").aggregate(
        total=Sum("importe")
    )["total"] or Decimal("0")
    return cuota.importe - aplicado


def _aplicar(pago: Pago) -> None:
    """Imputa el pago a las cuotas con saldo, de la más antigua a la más reciente (RN-03)."""
    restante = pago.importe
    for cuota in Cuota.objects.filter(contrato=pago.contrato).order_by("anio", "mes"):
        if restante <= 0:
            break
        saldo = saldo_cuota(cuota)
        if saldo <= 0:
            continue
        monto = min(saldo, restante)
        PagoCuota.objects.create(pago=pago, cuota=cuota, importe=monto)
        restante -= monto
    pago.excedente = max(restante, Decimal("0"))
    pago.estado = "confirmado"
    pago.save(update_fields=["excedente", "estado"])


def registrar_pago_efectivo(contrato, importe: Decimal, fecha: date) -> Pago:
    with transaction.atomic():
        pago = Pago.objects.create(contrato=contrato, medio="efectivo", importe=importe, fecha=fecha)
        _aplicar(pago)
    return pago


def reportar_transferencia(contrato, importe: Decimal, fecha: date, numero_operacion: str) -> Pago:
    """Reporta una transferencia. No cambia saldos hasta confirmarla (RN-12)."""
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
    if pago.estado != "reportado":
        raise ValueError("Solo se confirma un pago reportado.")
    with transaction.atomic():
        _aplicar(pago)


def rechazar_pago(pago: Pago) -> None:
    if pago.estado != "reportado":
        raise ValueError("Solo se rechaza un pago reportado.")
    pago.estado = "rechazado"
    pago.save(update_fields=["estado"])


def anular_pago(pago: Pago) -> None:
    """Anula sin borrar (RF-16). Deja de contar en saldos porque solo cuentan los confirmados."""
    if pago.estado != "confirmado":
        raise ValueError("Solo se anula un pago confirmado.")
    pago.estado = "anulado"
    pago.save(update_fields=["estado"])


def deuda_total(contrato, fecha_proceso: date, tasa_mensual: Decimal) -> Decimal:
    """Saldos abiertos + mora − saldo a favor (RF-15)."""
    total_saldos = Decimal("0")
    total_mora = Decimal("0")
    for cuota in contrato.cuotas.all():
        saldo = saldo_cuota(cuota)
        if saldo > 0:
            total_saldos += saldo
            meses = meses_completos_atraso(cuota.fecha_vencimiento, fecha_proceso)
            total_mora += mora(saldo, tasa_mensual, meses)
    saldo_favor = contrato.pagos.filter(estado="confirmado").aggregate(total=Sum("excedente"))["total"] or Decimal("0")
    return total_saldos + total_mora - saldo_favor


def actualizar_estados(fecha_proceso: date) -> int:
    """Recalcula el estado de cada cuota a la fecha de proceso (RF-09, RF-14). Devuelve cuántas cambiaron."""
    cambiadas = 0
    for cuota in Cuota.objects.all():
        saldo = saldo_cuota(cuota)
        nuevo = estado_cuota(cuota.importe, cuota.importe - saldo, fecha_proceso, cuota.fecha_vencimiento)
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
