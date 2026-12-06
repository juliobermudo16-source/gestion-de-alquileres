from datetime import date
from decimal import Decimal

from contratos.models import Contrato, Inquilino, Propiedad


class ContratoInvalido(Exception):
    """El contrato no cumple las reglas para registrarse (RF-05)."""


class ContratoSolapado(ContratoInvalido):
    """La propiedad ya tiene un contrato que comparte días con el nuevo (RN-01)."""


def registrar_contrato(
    propiedad: Propiedad,
    inquilino: Inquilino,
    fecha_inicio: date,
    fecha_fin: date,
    cuota_inicial: Decimal,
    porcentaje_ajuste: Decimal,
    dia_vencimiento: int = 10,
    porcentaje_honorarios: Decimal = Decimal("0"),
) -> Contrato:
    if not propiedad.activa:
        raise ContratoInvalido("La propiedad está dada de baja.")
    if not inquilino.activo:
        raise ContratoInvalido("El inquilino está dado de baja.")
    if not Decimal("0") <= porcentaje_honorarios <= Decimal("100"):
        raise ContratoInvalido("Los honorarios deben estar entre 0 y 100 %.")
    if fecha_fin <= fecha_inicio:
        raise ContratoInvalido("La fecha de fin debe ser posterior a la de inicio.")

    # Fechas inclusivas: dos rangos chocan si comparten al menos un día.
    solapan = Contrato.objects.filter(
        propiedad=propiedad,
        fecha_inicio__lte=fecha_fin,
        fecha_fin__gte=fecha_inicio,
    ).exists()
    if solapan:
        raise ContratoSolapado("La propiedad ya tiene un contrato en esas fechas.")

    return Contrato.objects.create(
        propiedad=propiedad,
        inquilino=inquilino,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        cuota_inicial=cuota_inicial,
        porcentaje_ajuste=porcentaje_ajuste,
        dia_vencimiento=dia_vencimiento,
        porcentaje_honorarios=porcentaje_honorarios,
    )
