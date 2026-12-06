from datetime import date
from decimal import Decimal
from unittest import TestCase

from cobranza.calculos import (
    ajustar_importe,
    estado_cuota,
    meses_completos_atraso,
    mora,
    vencimiento,
)


class AjusteTests(TestCase):
    # CA-03
    def test_ajuste_porcentaje(self):
        self.assertEqual(ajustar_importe(Decimal("1000.00"), Decimal("5")), Decimal("1050.00"))

    # CA-04
    def test_ajuste_redondeo_mitad_hacia_arriba(self):
        self.assertEqual(ajustar_importe(Decimal("1000.01"), Decimal("5")), Decimal("1050.01"))


class VencimientoTests(TestCase):
    # CA-05
    def test_vencimiento_fin_de_mes(self):
        self.assertEqual(vencimiento(2026, 4, 31), date(2026, 4, 30))

    def test_vencimiento_dia_normal(self):
        self.assertEqual(vencimiento(2026, 3, 10), date(2026, 3, 10))


class EstadoCuotaTests(TestCase):
    # CA-06
    def test_pendiente_sin_pagos(self):
        self.assertEqual(
            estado_cuota(Decimal("1000"), Decimal("0"), date(2026, 3, 5), date(2026, 3, 10)),
            "pendiente",
        )

    def test_parcial_con_saldo(self):
        self.assertEqual(
            estado_cuota(Decimal("1000"), Decimal("400"), date(2026, 3, 5), date(2026, 3, 10)),
            "parcial",
        )

    def test_pagada_saldo_cero(self):
        self.assertEqual(
            estado_cuota(Decimal("1000"), Decimal("1000"), date(2026, 3, 20), date(2026, 3, 10)),
            "pagada",
        )

    # CA-07
    def test_vencida_despues_del_vencimiento(self):
        self.assertEqual(
            estado_cuota(Decimal("1000"), Decimal("0"), date(2026, 3, 11), date(2026, 3, 10)),
            "vencida",
        )


class MoraTests(TestCase):
    # CA-08
    def test_mora_un_mes_completo(self):
        self.assertEqual(mora(Decimal("1000"), Decimal("2"), 1), Decimal("20.00"))

    def test_mora_sin_meses_completos_es_cero(self):
        self.assertEqual(mora(Decimal("1000"), Decimal("2"), 0), Decimal("0.00"))

    # PA-08 (supuesto: mes completo)
    def test_meses_completos_no_cuenta_atraso_parcial(self):
        self.assertEqual(meses_completos_atraso(date(2026, 3, 10), date(2026, 4, 9)), 0)

    def test_meses_completos_un_mes(self):
        self.assertEqual(meses_completos_atraso(date(2026, 3, 10), date(2026, 4, 10)), 1)

    def test_meses_completos_dos_meses(self):
        self.assertEqual(meses_completos_atraso(date(2026, 3, 10), date(2026, 5, 10)), 2)
