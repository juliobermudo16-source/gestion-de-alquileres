from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from contratos.models import Propietario
from liquidaciones.models import Liquidacion


class DescargaAdminTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser("admin", "admin@example.test", "clave-de-prueba")
        self.client.force_login(self.admin_user)
        propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        self.aprobada = Liquidacion.objects.create(propietario=propietario, anio=2026, mes=3, estado="aprobada")
        self.borrador = Liquidacion.objects.create(propietario=propietario, anio=2026, mes=4, estado="borrador")
        self.url = reverse("admin:liquidaciones_liquidacion_changelist")

    # CA-P07
    def test_descarga_aprobada(self):
        respuesta = self.client.post(self.url, {"action": "descargar_pdf", "_selected_action": [self.aprobada.pk]})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "application/pdf")
        self.assertIn("attachment", respuesta["Content-Disposition"])
        self.assertTrue(respuesta.content.startswith(b"%PDF"))

    # CA-P08
    def test_rechaza_borrador_y_seleccion_multiple(self):
        respuesta = self.client.post(self.url, {"action": "descargar_pdf", "_selected_action": [self.borrador.pk]}, follow=True)
        self.assertNotEqual(respuesta.get("Content-Type"), "application/pdf")
        self.assertContains(respuesta, "aprobada o publicada")

        respuesta = self.client.post(
            self.url,
            {"action": "descargar_pdf", "_selected_action": [self.aprobada.pk, self.borrador.pk]},
            follow=True,
        )
        self.assertNotEqual(respuesta.get("Content-Type"), "application/pdf")
        self.assertContains(respuesta, "una sola liquidación")


class ProteccionAdminTests(TestCase):
    """El admin no debe saltarse la inmutabilidad de lo aprobado (RN-10)."""

    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser("admin", "admin@example.test", "clave-de-prueba")
        )
        propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        self.aprobada = Liquidacion.objects.create(propietario=propietario, anio=2026, mes=3, estado="aprobada")
        self.borrador = Liquidacion.objects.create(propietario=propietario, anio=2026, mes=4, estado="borrador")

    def borrar_seleccion(self, *liquidaciones):
        self.client.post(
            reverse("admin:liquidaciones_liquidacion_changelist"),
            {"action": "delete_selected", "_selected_action": [l.pk for l in liquidaciones], "post": "yes"},
        )

    def test_borrado_masivo_respeta_aprobadas(self):
        self.borrar_seleccion(self.aprobada, self.borrador)
        self.assertTrue(Liquidacion.objects.filter(pk=self.aprobada.pk).exists())

    def test_borrado_masivo_de_borradores(self):
        self.borrar_seleccion(self.borrador)
        self.assertFalse(Liquidacion.objects.filter(pk=self.borrador.pk).exists())

    def test_aprobada_no_se_edita_ni_borra(self):
        cambio = reverse("admin:liquidaciones_liquidacion_change", args=[self.aprobada.pk])
        self.client.post(cambio, {"propietario": self.aprobada.propietario_id, "anio": 2026, "mes": 9})
        self.aprobada.refresh_from_db()
        self.assertEqual(self.aprobada.mes, 3)
        borrar = reverse("admin:liquidaciones_liquidacion_delete", args=[self.aprobada.pk])
        self.assertEqual(self.client.post(borrar, {"post": "yes"}).status_code, 403)
