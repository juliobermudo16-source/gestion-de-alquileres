"""Reglas de cálculo de cuotas, ajustes y mora.

Funciones puras: no dependen de Django ni de la base de datos.
Ver docs/specs/cobranza-cuotas-mensuales/spec.md.
"""

import calendar
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")


def ajustar_importe(importe: Decimal, porcentaje: Decimal) -> Decimal:
    """Importe nuevo = importe × (1 + porcentaje/100), redondeado a 2 decimales (RN-05)."""
    nuevo = importe * (Decimal("1") + porcentaje / Decimal("100"))
    return nuevo.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def vencimiento(anio: int, mes: int, dia_configurado: int) -> date:
    """Día de vencimiento del período. Si el día no existe en el mes, usa el último día (RN-02)."""
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    return date(anio, mes, min(dia_configurado, ultimo_dia))


def estado_cuota(importe: Decimal, pagado: Decimal, fecha_proceso: date, venc: date) -> str:
    """Estado de la cuota según pagos y fecha de proceso (RF-09)."""
    saldo = importe - pagado
    if saldo <= 0:
        return "pagada"
    if fecha_proceso > venc:
        return "vencida"
    if pagado > 0:
        return "parcial"
    return "pendiente"


def meses_completos_atraso(venc: date, fecha_proceso: date) -> int:
    """Cantidad de meses completos transcurridos desde el vencimiento (supuesto PA-08)."""
    if fecha_proceso <= venc:
        return 0
    meses = (fecha_proceso.year - venc.year) * 12 + (fecha_proceso.month - venc.month)
    if fecha_proceso.day < venc.day:
        meses -= 1
    return max(meses, 0)


def mora(saldo_vencido: Decimal, tasa_mensual: Decimal, meses: int) -> Decimal:
    """Interés fijo mensual sobre el saldo vencido (RN-04). No modifica el importe de la cuota."""
    return (saldo_vencido * tasa_mensual / Decimal("100") * meses).quantize(
        CENTAVO, rounding=ROUND_HALF_UP
    )
