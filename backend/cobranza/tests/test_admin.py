from datetime import date
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from cobranza.models import Cuota, EjecucionTarea, Pago
from cobranza.servicios import PagoInvalido, registrar_pago_efectivo, reportar_transferencia
from cobranza.tests.fabricas import crear_contrato


class AdminCobranzaTests(TestCase):
    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser("admin", "admin@example.test", "clave-de-prueba")
        )
        self.contrato = crear_contrato()
        self.url = reverse("admin:cobranza_pago_changelist")

    def test_modelos_registrados(self):
        for modelo in (Cuota, Pago, EjecucionTarea):
            self.assertIn(modelo, admin.site._registry, modelo.__name__)

    def test_confirmar_desde_el_admin(self):
        pago = reportar_transferencia(self.contrato, Decimal("300.00"), date(2026, 3, 9), "OP-1")
        self.client.post(self.url, {"action": "confirmar", "_selected_action": [pago.pk]})
        pago.refresh_from_db()
        self.assertEqual(pago.estado, "confirmado")

    def test_rechazar_desde_el_admin(self):
        pago = reportar_transferencia(self.contrato, Decimal("300.00"), date(2026, 3, 9), "OP-2")
        self.client.post(self.url, {"action": "rechazar", "_selected_action": [pago.pk]})
        pago.refresh_from_db()
        self.assertEqual(pago.estado, "rechazado")

    def test_pagos_no_se_editan_a_mano(self):
        pago = registrar_pago_efectivo(self.contrato, Decimal("100.00"), date(2026, 3, 9))
        cambio = reverse("admin:cobranza_pago_change", args=[pago.pk])
        self.client.post(cambio, {"importe": "99999", "estado": "confirmado"})
        pago.refresh_from_db()
        self.assertEqual(pago.importe, Decimal("100.00"))


class ImporteInvalidoTests(TestCase):
    def test_no_acepta_importes_no_positivos(self):
        contrato = crear_contrato()
        for importe in (Decimal("0"), Decimal("-10")):
            with self.subTest(importe=importe):
                with self.assertRaises(PagoInvalido):
                    registrar_pago_efectivo(contrato, importe, date(2026, 3, 9))
                with self.assertRaises(PagoInvalido):
                    reportar_transferencia(contrato, importe, date(2026, 3, 9), f"OP{importe}")
        self.assertEqual(Pago.objects.count(), 0)
