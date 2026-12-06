from datetime import date

from django.db import transaction

from contratos.models import Contrato
from reclamos.models import ESTADOS_RECLAMO, HistorialReclamo, Reclamo

ORDEN_ESTADOS = [codigo for codigo, _ in ESTADOS_RECLAMO]


class ReclamoInvalido(Exception):
    """El reclamo no cumple las reglas para registrarse o avanzar (RF-24, RF-25)."""


def crear_reclamo(contrato: Contrato, descripcion: str, fecha: date, responsable) -> Reclamo:
    if not descripcion or not descripcion.strip():
        raise ReclamoInvalido("El reclamo necesita una descripción.")
    if responsable is None:
        raise ReclamoInvalido("Todo reclamo tiene un responsable que lo registra.")
    if not contrato.fecha_inicio <= fecha <= contrato.fecha_fin:
        raise ReclamoInvalido("El reclamo debe estar dentro de la vigencia del contrato.")

    with transaction.atomic():
        reclamo = Reclamo.objects.create(
            propiedad=contrato.propiedad,
            contrato=contrato,
            descripcion=descripcion.strip(),
            fecha=fecha,
            estado="nuevo",
        )
        HistorialReclamo.objects.create(
            reclamo=reclamo, estado_anterior=None, estado_nuevo="nuevo", responsable=responsable
        )
    return reclamo


def cambiar_estado(reclamo: Reclamo, nuevo: str, responsable) -> None:
    if responsable is None:
        raise ReclamoInvalido("Todo cambio de estado tiene un responsable.")
    actual = reclamo.estado
    if actual not in ORDEN_ESTADOS or nuevo not in ORDEN_ESTADOS:
        raise ReclamoInvalido("Estado desconocido.")
    if ORDEN_ESTADOS.index(nuevo) != ORDEN_ESTADOS.index(actual) + 1:
        raise ReclamoInvalido(f"No se puede pasar de {actual} a {nuevo}; solo se avanza un paso.")

    with transaction.atomic():
        reclamo.estado = nuevo
        reclamo.save(update_fields=["estado"])
        HistorialReclamo.objects.create(
            reclamo=reclamo, estado_anterior=actual, estado_nuevo=nuevo, responsable=responsable
        )
