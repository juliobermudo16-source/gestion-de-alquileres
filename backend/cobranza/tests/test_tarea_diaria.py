from datetime import date
from decimal import Decimal

from django.test import Client, TestCase, override_settings

from cobranza.models import Cuota
from cobranza.tests.fabricas import crear_contrato
from cobranza.servicios import procesar_tarea_diaria

TOKEN = "token-de-prueba"


def contrato_vigente():
    return crear_contrato(porcentaje_ajuste=Decimal("0"))


class TareaDiariaTests(TestCase):
    # CA-T01
    def test_marca_vencida_al_dia_siguiente(self):
        contrato = contrato_vigente()
        cuota = Cuota.objects.create(contrato=contrato, anio=2026, mes=1, importe=Decimal("1000.00"),
                                     fecha_vencimiento=date(2026, 1, 10))
        procesar_tarea_diaria(date(2026, 1, 10))
        cuota.refresh_from_db()
        self.assertEqual(cuota.estado, "pendiente")
        procesar_tarea_diaria(date(2026, 1, 11))
        cuota.refresh_from_db()
        self.assertEqual(cuota.estado, "vencida")

    # CA-T02
    def test_genera_cuotas_del_mes(self):
        contrato_vigente()
        resultado = procesar_tarea_diaria(date(2026, 3, 1))
        self.assertEqual(resultado["cuotas_creadas"], 1)
        self.assertTrue(Cuota.objects.filter(anio=2026, mes=3).exists())

    # CA-T03
    def test_no_repite_el_mismo_dia(self):
        contrato_vigente()
        procesar_tarea_diaria(date(2026, 3, 1))
        resultado = procesar_tarea_diaria(date(2026, 3, 1))
        self.assertTrue(resultado["ya_ejecutada"])
        self.assertEqual(Cuota.objects.filter(anio=2026, mes=3).count(), 1)


@override_settings(TAREAS_TOKEN=TOKEN)
class EndpointTests(TestCase):
    URL = "/api/tareas/diarias/"

    # CA-T04
    def test_sin_token_401(self):
        self.assertEqual(Client().post(self.URL).status_code, 401)

    def test_token_incorrecto_401(self):
        respuesta = Client().post(self.URL, HTTP_AUTHORIZATION="Bearer otro")
        self.assertEqual(respuesta.status_code, 401)

    def test_sin_token_configurado_401(self):
        with override_settings(TAREAS_TOKEN=""):
            respuesta = Client().post(self.URL, HTTP_AUTHORIZATION="Bearer ")
        self.assertEqual(respuesta.status_code, 401)

    # CA-T05
    def test_get_405(self):
        respuesta = Client().get(self.URL, HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
        self.assertEqual(respuesta.status_code, 405)

    # CA-T06
    def test_token_valido_200(self):
        respuesta = Client().post(self.URL, HTTP_AUTHORIZATION=f"Bearer {TOKEN}")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("ya_ejecutada", respuesta.json())
