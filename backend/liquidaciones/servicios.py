import calendar
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Sum

from cobranza.models import PagoCuota
from contratos.models import Propietario
from liquidaciones.models import Gasto, Liquidacion, LiquidacionInmutable

CENTAVO = Decimal("0.01")


class LiquidacionInvalida(Exception):
    """Transición de estado no permitida (CA-L08)."""


def _rango_mes(anio: int, mes: int):
    ultimo = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, 1), date(anio, mes, ultimo)


def _cobrado_y_honorarios(propietario: Propietario, inicio: date, fin: date):
    """Cobrado del período y honorarios por contrato (RN-06). Solo pagos confirmados (RN-12)."""
    filas = (
        PagoCuota.objects.filter(
            pago__contrato__propiedad__propietario=propietario,
            pago__estado="confirmado",
            pago__fecha__range=(inicio, fin),
        )
        .values("pago__contrato_id", "pago__contrato__porcentaje_honorarios")
        .annotate(total=Sum("importe"))
    )
    cobrado = Decimal("0")
    honorarios = Decimal("0")
    for fila in filas:
        total = fila["total"]
        cobrado += total
        honorarios += (total * fila["pago__contrato__porcentaje_honorarios"] / Decimal("100")).quantize(
            CENTAVO, rounding=ROUND_HALF_UP
        )
    return cobrado, honorarios


def generar_liquidacion(propietario: Propietario, anio: int, mes: int) -> Liquidacion:
    """Genera o recalcula la liquidación del mes. Solo se recalcula mientras sea borrador (UC-11, A1)."""
    inicio, fin = _rango_mes(anio, mes)
    with transaction.atomic():
        liq, creada = Liquidacion.objects.get_or_create(propietario=propietario, anio=anio, mes=mes)
        if not creada and liq.estado != "borrador":
            raise LiquidacionInmutable("La liquidación ya fue aprobada y no se recalcula.")
        cobrado, honorarios = _cobrado_y_honorarios(propietario, inicio, fin)
        gastos = Gasto.objects.filter(
            propiedad__propietario=propietario, fecha__range=(inicio, fin)
        ).aggregate(total=Sum("importe"))["total"] or Decimal("0")
        liq.total_cobrado = cobrado
        liq.total_gastos = gastos
        liq.honorarios = honorarios
        liq.neto = cobrado - gastos - honorarios
        liq.save()
    return liq


def aprobar_liquidacion(liq: Liquidacion) -> None:
    if Liquidacion.objects.filter(pk=liq.pk, estado="borrador").update(estado="aprobada") != 1:
        raise LiquidacionInvalida("Solo se aprueba una liquidación en borrador.")
    liq.estado = "aprobada"


def publicar_liquidacion(liq: Liquidacion) -> None:
    if Liquidacion.objects.filter(pk=liq.pk, estado="aprobada").update(estado="publicada") != 1:
        raise LiquidacionInvalida("Solo se publica una liquidación aprobada.")
    liq.estado = "publicada"


def liquidaciones_visibles(propietario: Propietario):
    """Solo lo publicado llega al propietario (RF-18)."""
    return Liquidacion.objects.filter(propietario=propietario, estado="publicada")
