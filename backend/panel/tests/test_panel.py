import tempfile
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from cobranza.models import Cuota, Pago
from cobranza.servicios import generar_cuotas_periodo, reportar_transferencia, saldo_cuota
from contratos.models import AjusteContrato, Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato
from documentos.servicios import guardar_documento
from liquidaciones.models import Gasto, Liquidacion
from reclamos.servicios import crear_reclamo

Usuario = get_user_model()


@override_settings(PRIVATE_MEDIA_ROOT=tempfile.mkdtemp(), MORA_TASA_MENSUAL="2")
class PanelBase(TestCase):
    def setUp(self):
        self.hoy = timezone.localdate()
        self.personal = Usuario.objects.create_user(username="operador", password="x", is_staff=True)
        self.inquilino_usuario = Usuario.objects.create_user(username="rivas")
        self.propietario = Propietario.objects.create(nombre="J. Salazar", documento="10455667")
        self.propiedad = Propiedad.objects.create(
            nombre="Depto 2B", direccion="Av. José Pardo 480", distrito="Miraflores", propietario=self.propietario
        )
        Propiedad.objects.create(nombre="Depto 3A", direccion="Jr. Ayacucho 310", distrito="Surco", propietario=self.propietario)
        self.inquilino = Inquilino.objects.create(nombre="M. Rivas", documento="45819204", usuario=self.inquilino_usuario)
        inicio = date(self.hoy.year - 1, self.hoy.month, 1)
        self.contrato = registrar_contrato(
            self.propiedad, self.inquilino, inicio, date(self.hoy.year + 1, 12, 31),
            Decimal("1000.00"), Decimal("5"), dia_vencimiento=5, porcentaje_honorarios=Decimal("8"),
        )
        hace_dos_meses = self.hoy.replace(day=1) - timedelta(days=40)
        generar_cuotas_periodo(hace_dos_meses.year, hace_dos_meses.month)
        self.cuota_vencida = Cuota.objects.get(contrato=self.contrato, anio=hace_dos_meses.year, mes=hace_dos_meses.month)
        self.client.force_login(self.personal)


class AccesoTests(PanelBase):
    rutas = ("panel:inicio", "panel:propiedades", "panel:contratos", "panel:cuotas", "panel:inquilinos", "panel:liquidaciones")

    def test_sin_sesion_va_al_ingreso(self):
        self.client.logout()
        for ruta in self.rutas:
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(ruta))
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn("/cuenta/ingresar/", respuesta["Location"])

    def test_inquilino_no_entra_al_panel(self):
        self.client.force_login(self.inquilino_usuario)
        for ruta in self.rutas:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(reverse(ruta)).status_code, 403)
        pago = reportar_transferencia(self.contrato, Decimal("10"), self.hoy, "OP-X")
        self.assertEqual(self.client.post(reverse("panel:pago_confirmar", args=[pago.pk])).status_code, 403)
        pago.refresh_from_db()
        self.assertEqual(pago.estado, "reportado")

    def test_pantallas_responden_sin_elementos_de_prototipo(self):
        rutas = [reverse(r) for r in self.rutas] + [
            reverse("panel:contrato", args=[self.contrato.pk]),
            reverse("panel:inquilino", args=[self.inquilino.pk]),
        ]
        for url in rutas:
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertEqual(respuesta.status_code, 200)
                self.assertContains(respuesta, "RentaAndes")
                self.assertNotContains(respuesta, "Estados de vista")


class InicioTests(PanelBase):
    def test_cola_de_comprobantes_y_vencidas(self):
        pago = reportar_transferencia(self.contrato, Decimal("1000.00"), self.hoy, "OP-884210")
        guardar_documento("comprobante_pago", SimpleUploadedFile("c.pdf", b"%PDF-1.4\n%%EOF\n"), self.inquilino_usuario, pago=pago)
        respuesta = self.client.get(reverse("panel:inicio"))
        self.assertContains(respuesta, "OP-884210")
        self.assertContains(respuesta, "Ver comprobante")
        self.assertContains(respuesta, "1 pendiente")
        self.assertEqual([f["cuota"] for f in respuesta.context["vencidas"]][:1], [self.cuota_vencida])
        self.assertGreater(respuesta.context["saldo_mora"], Decimal("1000.00"))  # saldo + mora
        self.assertEqual(respuesta.context["alquiladas"], 1)
        self.assertEqual(respuesta.context["total_activas"], 2)

    def test_filtro_por_distrito(self):
        respuesta = self.client.get(reverse("panel:inicio"), {"distrito": "Surco"})
        self.assertEqual(respuesta.context["vencidas"], [])

    def test_confirmar_imputa_el_pago(self):
        pago = reportar_transferencia(self.contrato, Decimal("1000.00"), self.hoy, "OP-1")
        respuesta = self.client.post(reverse("panel:pago_confirmar", args=[pago.pk]), follow=True)
        self.assertContains(respuesta, "Comprobante confirmado")
        pago.refresh_from_db()
        self.assertEqual(pago.estado, "confirmado")
        self.assertEqual(saldo_cuota(self.cuota_vencida), Decimal("0"))

    def test_rechazar_no_toca_saldos(self):
        pago = reportar_transferencia(self.contrato, Decimal("1000.00"), self.hoy, "OP-2")
        self.client.post(reverse("panel:pago_rechazar", args=[pago.pk]))
        pago.refresh_from_db()
        self.assertEqual(pago.estado, "rechazado")
        self.assertEqual(saldo_cuota(self.cuota_vencida), Decimal("1000.00"))

    def test_confirmar_dos_veces_no_duplica(self):
        pago = reportar_transferencia(self.contrato, Decimal("400.00"), self.hoy, "OP-3")
        url = reverse("panel:pago_confirmar", args=[pago.pk])
        self.client.post(url)
        respuesta = self.client.post(url, follow=True)
        self.assertContains(respuesta, "Solo se confirma un pago reportado")
        self.assertEqual(saldo_cuota(self.cuota_vencida), Decimal("600.00"))

    def test_siguiente_externo_se_ignora(self):
        pago = reportar_transferencia(self.contrato, Decimal("10"), self.hoy, "OP-4")
        respuesta = self.client.post(
            reverse("panel:pago_rechazar", args=[pago.pk]), {"siguiente": "https://malicioso.example/"}
        )
        self.assertEqual(respuesta["Location"], reverse("panel:inicio"))


class PropiedadesYContratoTests(PanelBase):
    def test_listado_y_ficha(self):
        respuesta = self.client.get(reverse("panel:propiedades"), {"p": self.propiedad.pk})
        self.assertContains(respuesta, "Depto 2B")
        self.assertContains(respuesta, "Alquilada")
        self.assertContains(respuesta, "Disponible")
        self.assertEqual(respuesta.context["elegida"]["propiedad"], self.propiedad)

    def test_busqueda(self):
        respuesta = self.client.get(reverse("panel:propiedades"), {"q": "Surco"})
        self.assertEqual([f["propiedad"].nombre for f in respuesta.context["filas"]], ["Depto 3A"])

    def test_ficha_de_contrato_y_ajuste(self):
        url = reverse("panel:contrato", args=[self.contrato.pk])
        respuesta = self.client.get(url)
        self.assertContains(respuesta, self.contrato.codigo)
        self.assertContains(respuesta, "Inicio de contrato")
        proximo = respuesta.context["proximo"]
        self.assertIsNotNone(proximo)
        self.assertEqual(proximo["importe"], Decimal("1050.00"))

        self.client.post(url, {"fecha_vigencia": proximo["fecha"].isoformat()})
        ajuste = AjusteContrato.objects.get(contrato=self.contrato)
        self.assertEqual(ajuste.importe_nuevo, Decimal("1050.00"))

        respuesta = self.client.post(url, {"fecha_vigencia": proximo["fecha"].isoformat()})
        self.assertContains(respuesta, "Ya hay un ajuste con esa fecha")
        self.assertEqual(AjusteContrato.objects.count(), 1)

    def test_ajuste_fuera_del_contrato(self):
        respuesta = self.client.post(
            reverse("panel:contrato", args=[self.contrato.pk]), {"fecha_vigencia": "2040-01-01"}
        )
        self.assertContains(respuesta, "dentro del contrato")
        self.assertFalse(AjusteContrato.objects.exists())


class CuotasTests(PanelBase):
    def test_generar_cuotas_del_mes(self):
        url = reverse("panel:cuotas_generar")
        respuesta = self.client.post(url, {"anio": self.hoy.year, "mes": self.hoy.month}, follow=True)
        self.assertContains(respuesta, "Se generaron 1 cuota")
        self.assertTrue(Cuota.objects.filter(anio=self.hoy.year, mes=self.hoy.month).exists())
        respuesta = self.client.post(url, {"anio": self.hoy.year, "mes": self.hoy.month}, follow=True)
        self.assertContains(respuesta, "No había cuotas nuevas")

    def test_listado_estado_y_mora(self):
        c = self.cuota_vencida
        respuesta = self.client.get(reverse("panel:cuotas"), {"anio": c.anio, "mes": c.mes})
        fila = respuesta.context["filas"][0]
        self.assertEqual(fila["estado"], "vencida")
        self.assertEqual(fila["saldo"], Decimal("1000.00"))
        self.assertGreaterEqual(fila["mora"], Decimal("20.00"))
        self.assertEqual(respuesta.context["conteo"]["vencida"], 1)

    def test_pago_en_efectivo(self):
        c = self.cuota_vencida
        respuesta = self.client.get(reverse("panel:cuotas"), {"anio": c.anio, "mes": c.mes, "pagar": c.pk})
        self.assertContains(respuesta, "Registrar pago en efectivo")
        self.assertEqual(respuesta.context["form"].initial["importe"], Decimal("1000.00"))

        respuesta = self.client.post(
            reverse("panel:pago_efectivo", args=[c.pk]), {"importe": "400.00", "fecha": self.hoy.isoformat()}, follow=True
        )
        self.assertContains(respuesta, "Pago en efectivo registrado")
        self.assertEqual(saldo_cuota(c), Decimal("600.00"))
        self.assertEqual(Pago.objects.get().medio, "efectivo")

    def test_pago_en_efectivo_invalido(self):
        c = self.cuota_vencida
        respuesta = self.client.post(reverse("panel:pago_efectivo", args=[c.pk]), {"importe": "0", "fecha": ""}, follow=True)
        self.assertContains(respuesta, "No se registró el pago")
        self.assertFalse(Pago.objects.exists())


class InquilinoTests(PanelBase):
    def test_ficha_con_deuda_desglosada(self):
        respuesta = self.client.get(reverse("panel:inquilino", args=[self.inquilino.pk]))
        deuda = respuesta.context["deuda"]
        self.assertEqual(deuda["capital"], Decimal("1000.00"))
        self.assertEqual(deuda["total"], deuda["capital"] + deuda["mora"] - deuda["saldo_favor"])
        self.assertContains(respuesta, "DNI 45819204")

    def test_avanzar_reclamo(self):
        reclamo = crear_reclamo(self.contrato, "Filtración en lavadero", self.hoy, self.inquilino_usuario)
        url = reverse("panel:reclamo_avanzar", args=[reclamo.pk])
        respuesta = self.client.post(url, {"estado": "en_curso"}, follow=True)
        self.assertContains(respuesta, "En curso")
        reclamo.refresh_from_db()
        self.assertEqual(reclamo.estado, "en_curso")
        self.assertEqual(reclamo.historial.last().responsable, self.personal)

        respuesta = self.client.post(url, {"estado": "cerrado"}, follow=True)
        self.assertContains(respuesta, "solo se avanza un paso")
        reclamo.refresh_from_db()
        self.assertEqual(reclamo.estado, "en_curso")


class LiquidacionesTests(PanelBase):
    def test_flujo_completo(self):
        c = self.cuota_vencida
        from cobranza.servicios import registrar_pago_efectivo

        registrar_pago_efectivo(self.contrato, Decimal("1000.00"), date(c.anio, c.mes, 6))
        Gasto.objects.create(propiedad=self.propiedad, fecha=date(c.anio, c.mes, 15), concepto="Gasfitería", importe=Decimal("50.00"))
        periodo = {"propietario": self.propietario.pk, "anio": c.anio, "mes": c.mes}

        respuesta = self.client.get(reverse("panel:liquidaciones"), periodo)
        self.assertContains(respuesta, "Generar borrador")

        self.client.post(reverse("panel:liquidacion_generar"), periodo)
        liq = Liquidacion.objects.get()
        self.assertEqual((liq.total_cobrado, liq.honorarios, liq.total_gastos, liq.neto),
                         (Decimal("1000.00"), Decimal("80.00"), Decimal("50.00"), Decimal("870.00")))

        respuesta = self.client.get(reverse("panel:liquidaciones"), periodo)
        self.assertContains(respuesta, "Gasfitería")
        self.assertContains(respuesta, "Comisión de administración")
        self.assertEqual(self.client.get(reverse("panel:liquidacion_pdf", args=[liq.pk])).status_code, 302)

        self.client.post(reverse("panel:liquidacion_estado", args=[liq.pk, "aprobar"]))
        liq.refresh_from_db()
        self.assertEqual(liq.estado, "aprobada")
        respuesta = self.client.post(reverse("panel:liquidacion_generar"), periodo, follow=True)
        self.assertContains(respuesta, "no se recalcula")

        pdf = self.client.get(reverse("panel:liquidacion_pdf", args=[liq.pk]))
        self.assertEqual(pdf["Content-Type"], "application/pdf")

        self.client.post(reverse("panel:liquidacion_estado", args=[liq.pk, "publicar"]))
        liq.refresh_from_db()
        self.assertEqual(liq.estado, "publicada")

    def test_accion_desconocida(self):
        liq = Liquidacion.objects.create(propietario=self.propietario, anio=2026, mes=1)
        self.assertEqual(self.client.post(reverse("panel:liquidacion_estado", args=[liq.pk, "borrar"])).status_code, 404)


class PlazoTests(SimpleTestCase):
    def test_plazo_en_meses(self):
        from panel.views import plazo_en_meses

        self.assertEqual(plazo_en_meses(date(2026, 1, 1), date(2026, 12, 31)), 12)
        self.assertEqual(plazo_en_meses(date(2026, 4, 1), date(2028, 3, 31)), 24)
        self.assertEqual(plazo_en_meses(date(2026, 4, 15), date(2027, 4, 14)), 12)
        self.assertEqual(plazo_en_meses(date(2026, 4, 1), date(2028, 4, 1)), 24)
