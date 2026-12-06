from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from contratos.models import Contrato, Inquilino, Propietario, Propiedad
from contratos.servicios import ContratoInvalido, ContratoSolapado, registrar_contrato


def crear_base(documento="30111222"):
    propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
    propiedad = Propiedad.objects.create(direccion="Depto 2B", propietario=propietario)
    inquilino = Inquilino.objects.create(nombre="M. Rivas", documento=documento)
    return propiedad, inquilino


def datos_contrato(**extra):
    datos = dict(
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 12, 31),
        cuota_inicial=Decimal("1000.00"),
        porcentaje_ajuste=Decimal("5"),
        dia_vencimiento=10,
    )
    datos.update(extra)
    return datos


class InquilinoTests(TestCase):
    # CA-C01
    def test_documento_unico_entre_activos(self):
        Inquilino.objects.create(nombre="M. Rivas", documento="30111222")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Inquilino.objects.create(nombre="Otra persona", documento="30111222")

    # CA-C02
    def test_documento_libre_tras_baja(self):
        antiguo = Inquilino.objects.create(nombre="M. Rivas", documento="30111222")
        antiguo.activo = False
        antiguo.save()
        Inquilino.objects.create(nombre="Otra persona", documento="30111222")
        self.assertEqual(Inquilino.objects.filter(documento="30111222", activo=True).count(), 1)


class PropiedadTests(TestCase):
    # CA-C03
    def test_requiere_propietario(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Propiedad.objects.create(direccion="Depto 2B", propietario=None)

    # CA-C09
    def test_baja_conserva_contratos(self):
        propiedad, inquilino = crear_base()
        registrar_contrato(propiedad, inquilino, **datos_contrato())
        propiedad.activa = False
        propiedad.save()
        self.assertEqual(Contrato.objects.filter(propiedad=propiedad).count(), 1)
        self.assertFalse(Propiedad.objects.get(pk=propiedad.pk).activa)


class ContratoTests(TestCase):
    # CA-C04
    def test_fin_posterior_a_inicio(self):
        propiedad, inquilino = crear_base()
        with self.assertRaises(ContratoInvalido):
            registrar_contrato(
                propiedad, inquilino,
                **datos_contrato(fecha_inicio=date(2026, 1, 1), fecha_fin=date(2026, 1, 1)),
            )
        self.assertEqual(Contrato.objects.count(), 0)

    # CA-C05
    def test_rechaza_solapamiento(self):
        propiedad, inquilino = crear_base()
        registrar_contrato(propiedad, inquilino, **datos_contrato())
        with self.assertRaises(ContratoSolapado):
            registrar_contrato(
                propiedad, inquilino,
                **datos_contrato(fecha_inicio=date(2026, 12, 31), fecha_fin=date(2027, 6, 30)),
            )
        self.assertEqual(Contrato.objects.count(), 1)

    # CA-C06
    def test_acepta_dias_contiguos(self):
        propiedad, inquilino = crear_base()
        registrar_contrato(propiedad, inquilino, **datos_contrato())
        registrar_contrato(
            propiedad, inquilino,
            **datos_contrato(fecha_inicio=date(2027, 1, 1), fecha_fin=date(2027, 12, 31)),
        )
        self.assertEqual(Contrato.objects.filter(propiedad=propiedad).count(), 2)

    # CA-C07
    def test_propiedades_distintas_no_chocan(self):
        propiedad, inquilino = crear_base()
        otra = Propiedad.objects.create(direccion="Depto 3A", propietario=propiedad.propietario)
        registrar_contrato(propiedad, inquilino, **datos_contrato())
        registrar_contrato(otra, inquilino, **datos_contrato())
        self.assertEqual(Contrato.objects.count(), 2)

    # CA-C08
    def test_propiedad_dada_de_baja(self):
        propiedad, inquilino = crear_base()
        propiedad.activa = False
        propiedad.save()
        with self.assertRaises(ContratoInvalido):
            registrar_contrato(propiedad, inquilino, **datos_contrato())

    # CA-C10
    def test_inquilino_dado_de_baja(self):
        propiedad, inquilino = crear_base()
        inquilino.activo = False
        inquilino.save()
        with self.assertRaises(ContratoInvalido):
            registrar_contrato(propiedad, inquilino, **datos_contrato())
