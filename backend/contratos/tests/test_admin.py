from datetime import date
from decimal import Decimal

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from contratos.models import AjusteContrato, Contrato, Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato


class AdminRegistroTests(TestCase):
    # C-08
    def test_modelos_registrados(self):
        for modelo in (Propietario, Propiedad, Inquilino, Contrato):
            self.assertIn(modelo, admin.site._registry, modelo.__name__)


class AdminContratoTests(TestCase):
    """El formulario del admin aplica las mismas reglas que registrar_contrato."""

    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser("admin", "admin@example.test", "clave-de-prueba")
        )
        propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        self.propiedad = Propiedad.objects.create(direccion="Av. Pardo 480", propietario=propietario)
        self.inquilino = Inquilino.objects.create(nombre="M. Rivas", documento="30111222")
        self.existente = registrar_contrato(
            self.propiedad, self.inquilino, date(2026, 1, 1), date(2026, 12, 31), Decimal("1000"), Decimal("5")
        )

    def datos(self, **extra):
        datos = {
            "propiedad": self.propiedad.pk,
            "inquilino": self.inquilino.pk,
            "fecha_inicio": "2026-06-01",
            "fecha_fin": "2027-05-31",
            "cuota_inicial": "1200.00",
            "porcentaje_ajuste": "5",
            "porcentaje_honorarios": "8",
            "dia_vencimiento": "10",
        }
        datos.update(extra)
        return datos

    def test_rechaza_solapamiento(self):
        respuesta = self.client.post(reverse("admin:contratos_contrato_add"), self.datos())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya tiene un contrato en esas fechas")
        self.assertEqual(Contrato.objects.count(), 1)

    def test_rechaza_dia_de_vencimiento_invalido(self):
        respuesta = self.client.post(
            reverse("admin:contratos_contrato_add"),
            self.datos(fecha_inicio="2027-01-01", fecha_fin="2027-12-31", dia_vencimiento="40"),
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Contrato.objects.count(), 1)

    def test_editar_no_choca_consigo_mismo(self):
        url = reverse("admin:contratos_contrato_change", args=[self.existente.pk])
        respuesta = self.client.post(
            url, self.datos(fecha_inicio="2026-01-01", fecha_fin="2026-12-31", cuota_inicial="1100.00")
        )
        self.assertEqual(respuesta.status_code, 302)
        self.existente.refresh_from_db()
        self.assertEqual(self.existente.cuota_inicial, Decimal("1100.00"))

    def test_ajustes_de_solo_lectura(self):
        modelo_admin = admin.site._registry[AjusteContrato]
        peticion = type("Peticion", (), {"user": get_user_model().objects.get(username="admin")})()
        self.assertFalse(modelo_admin.has_add_permission(peticion))
        self.assertFalse(modelo_admin.has_change_permission(peticion))
        self.assertFalse(modelo_admin.has_delete_permission(peticion))
