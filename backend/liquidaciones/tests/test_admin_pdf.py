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
