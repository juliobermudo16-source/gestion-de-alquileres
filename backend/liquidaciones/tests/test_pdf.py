import io
from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings
from pypdf import PdfReader

from cobranza.servicios import generar_cuotas_periodo, registrar_pago_efectivo
from contratos.models import Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato
from liquidaciones.models import Gasto
from liquidaciones.pdf import generar_pdf_liquidacion
from liquidaciones.servicios import LiquidacionInvalida, aprobar_liquidacion, generar_liquidacion, publicar_liquidacion


def texto_del_pdf(contenido: bytes) -> str:
    lector = PdfReader(io.BytesIO(contenido))
    return "\n".join(pagina.extract_text() for pagina in lector.pages)


@override_settings(INMOBILIARIA_NOMBRE="Administradora Demo SAC", INMOBILIARIA_RUC="20601234567")
class PdfLiquidacionTests(TestCase):
    """Escenario de referencia de la spec de liquidaciones: neto 1.650,00 en marzo de 2026."""

    def setUp(self):
        self.propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        prop_a = Propiedad.objects.create(direccion="Depto A", propietario=self.propietario)
        prop_b = Propiedad.objects.create(direccion="Depto B", propietario=self.propietario)
        contrato_a = registrar_contrato(
            prop_a, Inquilino.objects.create(nombre="M. Rivas", documento="30111222"),
            fecha_inicio=date(2026, 1, 1), fecha_fin=date(2027, 12, 31),
            cuota_inicial=Decimal("1000.00"), porcentaje_ajuste=Decimal("0"),
            porcentaje_honorarios=Decimal("5"),
        )
        contrato_b = registrar_contrato(
            prop_b, Inquilino.objects.create(nombre="L. Paz", documento="30333444"),
            fecha_inicio=date(2026, 1, 1), fecha_fin=date(2027, 12, 31),
            cuota_inicial=Decimal("1000.00"), porcentaje_ajuste=Decimal("0"),
            porcentaje_honorarios=Decimal("10"),
        )
        generar_cuotas_periodo(2026, 3)
        registrar_pago_efectivo(contrato_a, Decimal("1000.00"), date(2026, 3, 5))
        registrar_pago_efectivo(contrato_b, Decimal("1000.00"), date(2026, 3, 6))
        Gasto.objects.create(propiedad=prop_a, fecha=date(2026, 3, 15), concepto="Reparación", importe=Decimal("200.00"))
        self.liq = generar_liquidacion(self.propietario, 2026, 3)

    # CA-P01
    def test_borrador_no_tiene_pdf(self):
        with self.assertRaises(LiquidacionInvalida):
            generar_pdf_liquidacion(self.liq)

    # CA-P02
    def test_aprobada_genera_pdf(self):
        aprobar_liquidacion(self.liq)
        contenido = generar_pdf_liquidacion(self.liq)
        self.assertTrue(contenido.startswith(b"%PDF"))

    # CA-P03
    def test_incluye_periodo_y_saldo(self):
        aprobar_liquidacion(self.liq)
        texto = texto_del_pdf(generar_pdf_liquidacion(self.liq))
        self.assertIn("marzo de 2026", texto)
        self.assertIn("1,650.00", texto)

    # CA-P04
    def test_importes_con_formato(self):
        aprobar_liquidacion(self.liq)
        texto = texto_del_pdf(generar_pdf_liquidacion(self.liq))
        for importe in ("S/ 2,000.00", "S/ 200.00", "S/ 150.00"):
            self.assertIn(importe, texto)

    # CA-P05
    def test_datos_inmobiliaria(self):
        aprobar_liquidacion(self.liq)
        texto = texto_del_pdf(generar_pdf_liquidacion(self.liq))
        self.assertIn("Administradora Demo SAC", texto)
        self.assertIn("20601234567", texto)

    # CA-P06
    def test_publicada_genera_pdf(self):
        aprobar_liquidacion(self.liq)
        publicar_liquidacion(self.liq)
        self.assertTrue(generar_pdf_liquidacion(self.liq).startswith(b"%PDF"))
