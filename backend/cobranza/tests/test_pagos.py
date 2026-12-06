from datetime import date
from decimal import Decimal

from django.test import TestCase

from cobranza.models import Cuota
from cobranza.tests.fabricas import crear_contrato
from cobranza.servicios import (
    OperacionDuplicada,
    anular_pago,
    confirmar_pago,
    deuda_total,
    registrar_pago_efectivo,
    reportar_transferencia,
    rechazar_pago,
    saldo_cuota,
)


class Base(TestCase):
    def setUp(self):
        self.contrato = crear_contrato(porcentaje_ajuste=Decimal("0"))
        self.c1 = Cuota.objects.create(contrato=self.contrato, anio=2026, mes=1,
                                       importe=Decimal("1000.00"), fecha_vencimiento=date(2026, 1, 10))
        self.c2 = Cuota.objects.create(contrato=self.contrato, anio=2026, mes=2,
                                       importe=Decimal("1000.00"), fecha_vencimiento=date(2026, 2, 10))


class PagoEfectivoTests(Base):
    # CA-P01
    def test_imputa_a_cuota_mas_antigua_primero(self):
        registrar_pago_efectivo(self.contrato, Decimal("1500.00"), date(2026, 2, 1))
        self.assertEqual(saldo_cuota(self.c1), Decimal("0"))
        self.assertEqual(saldo_cuota(self.c2), Decimal("500.00"))

    # CA-P02
    def test_pago_parcial_deja_saldo(self):
        registrar_pago_efectivo(self.contrato, Decimal("400.00"), date(2026, 1, 5))
        self.assertEqual(saldo_cuota(self.c1), Decimal("600.00"))

    # CA-P03
    def test_excedente_queda_como_saldo_a_favor(self):
        registrar_pago_efectivo(self.contrato, Decimal("2500.00"), date(2026, 2, 1))
        self.assertEqual(deuda_total(self.contrato, date(2026, 2, 1), Decimal("0")), Decimal("-500.00"))


class TransferenciaTests(Base):
    # CA-P04
    def test_reportada_no_cambia_saldo(self):
        reportar_transferencia(self.contrato, Decimal("1000.00"), date(2026, 1, 9), "OP-1")
        self.assertEqual(saldo_cuota(self.c1), Decimal("1000.00"))

    # CA-P05
    def test_confirmar_aplica_el_pago(self):
        pago = reportar_transferencia(self.contrato, Decimal("1000.00"), date(2026, 1, 9), "OP-2")
        confirmar_pago(pago)
        self.assertEqual(saldo_cuota(self.c1), Decimal("0"))

    # CA-P06
    def test_rechazada_no_cambia_saldo(self):
        pago = reportar_transferencia(self.contrato, Decimal("1000.00"), date(2026, 1, 9), "OP-3")
        rechazar_pago(pago)
        self.assertEqual(saldo_cuota(self.c1), Decimal("1000.00"))

    # CA-P07
    def test_numero_de_operacion_no_se_repite(self):
        reportar_transferencia(self.contrato, Decimal("1000.00"), date(2026, 1, 9), "OP-4")
        with self.assertRaises(OperacionDuplicada):
            reportar_transferencia(self.contrato, Decimal("1000.00"), date(2026, 1, 9), "OP-4")


class AnulacionTests(Base):
    # CA-P08
    def test_anulado_deja_de_contar(self):
        pago = registrar_pago_efectivo(self.contrato, Decimal("1000.00"), date(2026, 1, 5))
        anular_pago(pago)
        self.assertEqual(saldo_cuota(self.c1), Decimal("1000.00"))
        pago.refresh_from_db()
        self.assertEqual(pago.estado, "anulado")


class DeudaTotalTests(Base):
    # CA-P09
    def test_deuda_con_mora_de_un_mes_completo(self):
        # Cuota de enero vence el 10/01; a la fecha 10/02 lleva un mes completo de atraso.
        # Solo la cuota de enero está vencida en esa fecha.
        self.c2.delete()
        deuda = deuda_total(self.contrato, date(2026, 2, 10), Decimal("2"))
        self.assertEqual(deuda, Decimal("1020.00"))

    # CA-P10
    def test_calcular_deuda_no_altera_la_cuota(self):
        deuda_total(self.contrato, date(2026, 3, 15), Decimal("2"))
        self.c1.refresh_from_db()
        self.assertEqual(self.c1.importe, Decimal("1000.00"))
