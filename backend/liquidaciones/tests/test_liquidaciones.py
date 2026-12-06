from datetime import date
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from cobranza.servicios import anular_pago, generar_cuotas_periodo, registrar_pago_efectivo, reportar_transferencia
from contratos.models import Inquilino, Propietario, Propiedad
from contratos.servicios import ContratoInvalido, registrar_contrato
from liquidaciones.models import LiquidacionInmutable, Gasto, Liquidacion
from liquidaciones.servicios import (
    LiquidacionInvalida,
    aprobar_liquidacion,
    generar_liquidacion,
    liquidaciones_visibles,
    publicar_liquidacion,
)


def contrato_de(propiedad, inquilino, honorarios, documento_suffix=""):
    return registrar_contrato(
        propiedad, inquilino,
        fecha_inicio=date(2026, 1, 1), fecha_fin=date(2027, 12, 31),
        cuota_inicial=Decimal("1000.00"), porcentaje_ajuste=Decimal("0"),
        dia_vencimiento=10, porcentaje_honorarios=Decimal(honorarios),
    )


class Escenario(TestCase):
    """Propietario con dos propiedades, cada una con su contrato, y cuotas de marzo de 2026 generadas."""

    def setUp(self):
        self.propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        self.prop_a = Propiedad.objects.create(direccion="Depto A", propietario=self.propietario)
        self.prop_b = Propiedad.objects.create(direccion="Depto B", propietario=self.propietario)
        self.inq_a = Inquilino.objects.create(nombre="M. Rivas", documento="30111222")
        self.inq_b = Inquilino.objects.create(nombre="L. Paz", documento="30333444")
        self.contrato_a = contrato_de(self.prop_a, self.inq_a, "5")
        self.contrato_b = contrato_de(self.prop_b, self.inq_b, "10")
        generar_cuotas_periodo(2026, 3)

    def caso_de_referencia(self):
        registrar_pago_efectivo(self.contrato_a, Decimal("1000.00"), date(2026, 3, 5))
        registrar_pago_efectivo(self.contrato_b, Decimal("1000.00"), date(2026, 3, 6))
        Gasto.objects.create(propiedad=self.prop_a, fecha=date(2026, 3, 15), concepto="Reparación", importe=Decimal("200.00"))
        Gasto.objects.create(propiedad=self.prop_a, fecha=date(2026, 2, 10), concepto="Impuesto", importe=Decimal("999.00"))


class ContratoHonorariosTests(TestCase):
    # CA-L10
    def test_rechaza_fuera_de_rango(self):
        propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        propiedad = Propiedad.objects.create(direccion="Depto A", propietario=propietario)
        inquilino = Inquilino.objects.create(nombre="M. Rivas", documento="30111222")
        for valor in ("-1", "101"):
            with self.subTest(valor=valor), self.assertRaises(ContratoInvalido):
                contrato_de(propiedad, inquilino, valor)


class CobradoYGastosTests(Escenario):
    # CA-L01
    def test_solo_pagos_confirmados(self):
        registrar_pago_efectivo(self.contrato_a, Decimal("1000.00"), date(2026, 3, 5))
        reportar_transferencia(self.contrato_b, Decimal("1000.00"), date(2026, 3, 6), "OP-100")
        anulado = registrar_pago_efectivo(self.contrato_b, Decimal("500.00"), date(2026, 3, 7))
        anular_pago(anulado)
        liq = generar_liquidacion(self.propietario, 2026, 3)
        self.assertEqual(liq.total_cobrado, Decimal("1000.00"))

    # CA-L03
    def test_gasto_solo_en_su_mes(self):
        self.caso_de_referencia()
        liq = generar_liquidacion(self.propietario, 2026, 3)
        self.assertEqual(liq.total_gastos, Decimal("200.00"))


class CalculoTests(Escenario):
    # CA-L02
    def test_honorarios_por_contrato(self):
        registrar_pago_efectivo(self.contrato_a, Decimal("333.33"), date(2026, 3, 5))
        liq = generar_liquidacion(self.propietario, 2026, 3)
        # 5 % de 333,33 = 16,6665 → 16,67 con ROUND_HALF_UP
        self.assertEqual(liq.honorarios, Decimal("16.67"))

    # CA-L04
    def test_caso_de_referencia(self):
        self.caso_de_referencia()
        liq = generar_liquidacion(self.propietario, 2026, 3)
        self.assertEqual(liq.total_cobrado, Decimal("2000.00"))
        self.assertEqual(liq.total_gastos, Decimal("200.00"))
        self.assertEqual(liq.honorarios, Decimal("150.00"))
        self.assertEqual(liq.neto, Decimal("1650.00"))


class GeneracionTests(Escenario):
    # CA-L05
    def test_recalcula_borrador_sin_duplicar(self):
        registrar_pago_efectivo(self.contrato_a, Decimal("1000.00"), date(2026, 3, 5))
        generar_liquidacion(self.propietario, 2026, 3)
        registrar_pago_efectivo(self.contrato_b, Decimal("1000.00"), date(2026, 3, 6))
        liq = generar_liquidacion(self.propietario, 2026, 3)
        self.assertEqual(Liquidacion.objects.filter(propietario=self.propietario, anio=2026, mes=3).count(), 1)
        self.assertEqual(liq.total_cobrado, Decimal("2000.00"))
        self.assertEqual(liq.estado, "borrador")

    # CA-L09
    def test_mes_sin_movimientos(self):
        liq = generar_liquidacion(self.propietario, 2026, 4)
        self.assertEqual(liq.neto, Decimal("0.00"))


class EstadosTests(Escenario):
    # CA-L06
    def test_aprobada_no_se_modifica(self):
        liq = generar_liquidacion(self.propietario, 2026, 3)
        aprobar_liquidacion(liq)
        with self.assertRaises(LiquidacionInmutable):
            generar_liquidacion(self.propietario, 2026, 3)
        with self.assertRaises(LiquidacionInmutable):
            liq.delete()

    # CA-L07
    def test_visible_solo_publicada(self):
        liq = generar_liquidacion(self.propietario, 2026, 3)
        self.assertEqual(list(liquidaciones_visibles(self.propietario)), [])
        aprobar_liquidacion(liq)
        self.assertEqual(list(liquidaciones_visibles(self.propietario)), [])
        publicar_liquidacion(liq)
        self.assertEqual(list(liquidaciones_visibles(self.propietario)), [liq])

    # CA-L08
    def test_transiciones(self):
        liq = generar_liquidacion(self.propietario, 2026, 3)
        with self.assertRaises(LiquidacionInvalida):
            publicar_liquidacion(liq)
        aprobar_liquidacion(liq)
        with self.assertRaises(LiquidacionInvalida):
            aprobar_liquidacion(liq)

    def test_unica_por_propietario_y_periodo(self):
        generar_liquidacion(self.propietario, 2026, 3)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Liquidacion.objects.create(propietario=self.propietario, anio=2026, mes=3)
