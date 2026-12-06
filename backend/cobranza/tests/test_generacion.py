from datetime import date
from decimal import Decimal

from django.test import TestCase

from cobranza.models import Cuota
from cobranza.servicios import generar_cuotas_periodo, registrar_ajuste
from cobranza.tests.fabricas import crear_contrato
from contratos.models import AjusteContrato, AjusteInmutable, Contrato


class GeneracionCuotasTests(TestCase):
    # CA-01
    def test_genera_una_cuota_con_vencimiento_el_10(self):
        contrato = crear_contrato()
        generar_cuotas_periodo(2026, 3)
        cuota = Cuota.objects.get(contrato=contrato, anio=2026, mes=3)
        self.assertEqual(cuota.importe, Decimal("1000.00"))
        self.assertEqual(cuota.fecha_vencimiento, date(2026, 3, 10))

    # CA-02
    def test_generar_dos_veces_no_duplica(self):
        crear_contrato()
        generar_cuotas_periodo(2026, 3)
        creadas = generar_cuotas_periodo(2026, 3)
        self.assertEqual(creadas, 0)
        self.assertEqual(Cuota.objects.filter(anio=2026, mes=3).count(), 1)

    # CA-10
    def test_no_genera_despues_del_fin_de_contrato(self):
        crear_contrato(fecha_fin=date(2026, 2, 28))
        generar_cuotas_periodo(2026, 3)
        self.assertEqual(Cuota.objects.count(), 0)

    # CA-03 (ajuste aplicado a la cuota del período siguiente)
    def test_cuota_usa_importe_del_ultimo_ajuste(self):
        contrato = crear_contrato()
        registrar_ajuste(contrato, date(2026, 3, 1))
        generar_cuotas_periodo(2026, 3)
        self.assertEqual(Cuota.objects.get(contrato=contrato, mes=3).importe, Decimal("1050.00"))


class AjusteInmutableTests(TestCase):
    # CA-11
    def test_ajuste_no_se_puede_editar(self):
        contrato = crear_contrato()
        ajuste = registrar_ajuste(contrato, date(2026, 3, 1))
        ajuste.importe_nuevo = Decimal("9999.00")
        with self.assertRaises(AjusteInmutable):
            ajuste.save()

    def test_ajuste_no_se_puede_borrar(self):
        contrato = crear_contrato()
        ajuste = registrar_ajuste(contrato, date(2026, 3, 1))
        with self.assertRaises(AjusteInmutable):
            ajuste.delete()
        self.assertEqual(AjusteContrato.objects.count(), 1)
