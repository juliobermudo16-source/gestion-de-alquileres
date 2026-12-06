import itertools
from datetime import date
from decimal import Decimal

from contratos.models import Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato

_secuencia = itertools.count(1)


def crear_contrato(**extra):
    """Crea propietario, propiedad, inquilino y un contrato válido para las pruebas de cobranza."""
    n = next(_secuencia)
    propietario = Propietario.objects.create(nombre=f"Propietario {n}", documento=f"1{n:07d}")
    propiedad = Propiedad.objects.create(direccion=f"Depto {n}", propietario=propietario)
    inquilino = Inquilino.objects.create(nombre=f"Inquilino {n}", documento=f"3{n:07d}")
    datos = dict(
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2027, 12, 31),
        cuota_inicial=Decimal("1000.00"),
        porcentaje_ajuste=Decimal("5"),
        dia_vencimiento=10,
    )
    datos.update(extra)
    return registrar_contrato(propiedad, inquilino, **datos)
