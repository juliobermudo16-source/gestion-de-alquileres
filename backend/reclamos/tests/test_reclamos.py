from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.test import TestCase

from contratos.models import Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato
from reclamos.models import HistorialReclamo, Reclamo, ReclamoInmutable
from reclamos.servicios import ReclamoInvalido, cambiar_estado, crear_reclamo


class Base(TestCase):
    def setUp(self):
        propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        self.propiedad = Propiedad.objects.create(direccion="Depto 2B", propietario=propietario)
        inquilino = Inquilino.objects.create(nombre="M. Rivas", documento="30111222")
        self.contrato = registrar_contrato(
            self.propiedad, inquilino,
            fecha_inicio=date(2026, 1, 1), fecha_fin=date(2027, 12, 31),
            cuota_inicial=Decimal("1000.00"), porcentaje_ajuste=Decimal("0"),
        )
        self.operador = get_user_model().objects.create_user(username="operador1")


class ReclamoCreacionTests(Base):
    # CA-R01
    def test_rechaza_descripcion_vacia(self):
        for texto in ("", "   "):
            with self.subTest(texto=texto), self.assertRaises(ReclamoInvalido):
                crear_reclamo(self.contrato, texto, date(2026, 6, 1), self.operador)

    # CA-R02
    def test_rechaza_fuera_de_vigencia(self):
        with self.assertRaises(ReclamoInvalido):
            crear_reclamo(self.contrato, "Canilla rota", date(2028, 1, 1), self.operador)
        self.assertEqual(Reclamo.objects.count(), 0)

    # CA-R03
    def test_nace_nuevo_con_historial(self):
        reclamo = crear_reclamo(self.contrato, "Canilla rota", date(2026, 6, 1), self.operador)
        self.assertEqual(reclamo.estado, "nuevo")
        registro = HistorialReclamo.objects.get(reclamo=reclamo)
        self.assertEqual(registro.estado_nuevo, "nuevo")
        self.assertEqual(registro.responsable, self.operador)

    # CA-R07
    def test_propiedad_del_contrato(self):
        reclamo = crear_reclamo(self.contrato, "Canilla rota", date(2026, 6, 1), self.operador)
        self.assertEqual(reclamo.propiedad, self.propiedad)


class EstadosTests(Base):
    def setUp(self):
        super().setUp()
        self.reclamo = crear_reclamo(self.contrato, "Canilla rota", date(2026, 6, 1), self.operador)

    # CA-R04
    def test_avanza_un_paso(self):
        cambiar_estado(self.reclamo, "en_curso", self.operador)
        cambiar_estado(self.reclamo, "resuelto", self.operador)
        cambiar_estado(self.reclamo, "cerrado", self.operador)
        self.assertEqual(Reclamo.objects.get(pk=self.reclamo.pk).estado, "cerrado")

    def test_rechaza_salto(self):
        with self.assertRaises(ReclamoInvalido):
            cambiar_estado(self.reclamo, "resuelto", self.operador)
        self.assertEqual(Reclamo.objects.get(pk=self.reclamo.pk).estado, "nuevo")

    # CA-R05
    def test_cada_cambio_registra_historial(self):
        cambiar_estado(self.reclamo, "en_curso", self.operador)
        registros = HistorialReclamo.objects.filter(reclamo=self.reclamo).order_by("pk")
        self.assertEqual(registros.count(), 2)  # alta + cambio
        ultimo = registros.last()
        self.assertEqual((ultimo.estado_anterior, ultimo.estado_nuevo), ("nuevo", "en_curso"))
        self.assertEqual(ultimo.responsable, self.operador)
        self.assertIsNotNone(ultimo.fecha)

    # CA-R08
    def test_requiere_responsable(self):
        with self.assertRaises(ReclamoInvalido):
            cambiar_estado(self.reclamo, "en_curso", None)


class HistorialTests(Base):
    # CA-R06
    def test_no_se_modifica_ni_borra(self):
        reclamo = crear_reclamo(self.contrato, "Canilla rota", date(2026, 6, 1), self.operador)
        registro = HistorialReclamo.objects.get(reclamo=reclamo)
        with self.assertRaises(ReclamoInmutable):
            registro.estado_nuevo = "cerrado"
            registro.save()
        with self.assertRaises(ReclamoInmutable):
            registro.delete()
