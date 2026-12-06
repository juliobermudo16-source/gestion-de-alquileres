import tempfile
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from cobranza.models import Cuota, Pago
from cobranza.servicios import generar_cuotas_periodo, registrar_pago_efectivo, reportar_transferencia, saldo_cuota
from contratos.models import Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato
from reclamos.models import Reclamo
from reclamos.servicios import crear_reclamo

Usuario = get_user_model()


def contrato_para(inquilino, direccion):
    propietario = Propietario.objects.get_or_create(documento="10455667", defaults={"nombre": "R. Soto"})[0]
    propiedad = Propiedad.objects.create(direccion=direccion, propietario=propietario)
    return registrar_contrato(
        propiedad, inquilino,
        fecha_inicio=date(2026, 1, 1), fecha_fin=date(2027, 12, 31),
        cuota_inicial=Decimal("1000.00"), porcentaje_ajuste=Decimal("0"),
    )


@override_settings(
    INMOBILIARIA_CUENTA="BCP 191-12345678-0-12 (cuenta corriente)",
    PRIVATE_MEDIA_ROOT=tempfile.mkdtemp(),
)
class PortalBase(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="rivas")
        self.inquilino = Inquilino.objects.create(nombre="M. Rivas", documento="30111222", usuario=self.usuario)
        self.contrato = contrato_para(self.inquilino, "Depto 2B")

        otro_usuario = Usuario.objects.create_user(username="paz")
        self.otro = Inquilino.objects.create(nombre="L. Paz", documento="30333444", usuario=otro_usuario)
        self.contrato_ajeno = contrato_para(self.otro, "Depto 9Z")

        generar_cuotas_periodo(2026, 3)
        self.cuota_propia = Cuota.objects.get(contrato=self.contrato, anio=2026, mes=3)
        self.cuota_ajena = Cuota.objects.get(contrato=self.contrato_ajeno, anio=2026, mes=3)
        self.client.force_login(self.usuario)


class AccesoTests(PortalBase):
    # CA-I01
    def test_sin_sesion_redirige(self):
        self.client.logout()
        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/cuenta/ingresar/", respuesta["Location"])

    # CA-I02
    def test_sin_inquilino_403(self):
        sin_perfil = Usuario.objects.create_user(username="visitante")
        self.client.force_login(sin_perfil)
        self.assertEqual(self.client.get(reverse("portal:inicio")).status_code, 403)


class InicioTests(PortalBase):
    # CA-I03
    def test_muestra_saldo_y_cuotas_propias(self):
        registrar_pago_efectivo(self.contrato, Decimal("400.00"), date(2026, 3, 5))
        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "S/ 600.00")
        self.assertNotContains(respuesta, "Depto 9Z")
        self.assertEqual(respuesta.context["saldo_total"], Decimal("600.00"))

    # CA-I04
    def test_muestra_cuenta_bancaria(self):
        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertContains(respuesta, "BCP 191-12345678-0-12")

    def test_muestra_interes_por_mora(self):
        # La cuota de marzo 2026 venció hace más de un mes: hay mora informativa.
        respuesta = self.client.get(reverse("portal:inicio"))
        self.assertGreater(respuesta.context["mora"], 0)
        self.assertContains(respuesta, "Interés por mora")


class ReportarTests(PortalBase):
    def datos(self, **extra):
        datos = {
            "contrato": self.contrato.pk,
            "importe": "1000.00",
            "fecha": "2026-03-09",
            "numero_operacion": "OP-7781",
            "comprobante": SimpleUploadedFile("comprobante.pdf", b"%PDF-1.4\n%%EOF\n"),
        }
        datos.update(extra)
        return datos

    # CA-I05
    def test_crea_reportado_sin_cambiar_saldo(self):
        antes = saldo_cuota(self.cuota_propia)
        respuesta = self.client.post(reverse("portal:reportar"), self.datos())
        self.assertEqual(respuesta.status_code, 302)
        pago = Pago.objects.get(numero_operacion="OP-7781")
        self.assertEqual(pago.estado, "reportado")
        self.assertEqual(saldo_cuota(self.cuota_propia), antes)

    # CA-I06
    def test_contrato_ajeno_404(self):
        respuesta = self.client.post(reverse("portal:reportar"), self.datos(contrato=self.contrato_ajeno.pk))
        self.assertEqual(respuesta.status_code, 404)
        self.assertFalse(Pago.objects.filter(numero_operacion="OP-7781").exists())

    # CA-I07
    def test_rechaza_importe_no_positivo(self):
        for importe in ("0", "-50"):
            with self.subTest(importe=importe):
                respuesta = self.client.post(reverse("portal:reportar"), self.datos(importe=importe))
                self.assertEqual(respuesta.status_code, 200)
                self.assertTrue(respuesta.context["form"].errors)
        self.assertEqual(Pago.objects.count(), 0)

    # CA-I08
    def test_operacion_repetida(self):
        reportar_transferencia(self.contrato, Decimal("1000.00"), date(2026, 3, 9), "OP-7781")
        respuesta = self.client.post(reverse("portal:reportar"), self.datos())
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "ya fue reportado")
        self.assertEqual(Pago.objects.filter(numero_operacion="OP-7781").count(), 1)

    def test_descuenta_lo_ya_reportado_del_importe_a_transferir(self):
        reportar_transferencia(self.contrato, Decimal("400.00"), date(2026, 3, 9), "OP-1")
        respuesta = self.client.get(reverse("portal:reportar"))
        self.assertEqual(respuesta.context["saldo_total"], Decimal("1000.00"))
        self.assertEqual(respuesta.context["por_transferir"], Decimal("600.00"))
        self.assertContains(respuesta, "en validación")


class AislamientoTests(PortalBase):
    # CA-I09
    def test_mis_pagos_solo_propios(self):
        reportar_transferencia(self.contrato, Decimal("100.00"), date(2026, 3, 9), "OP-PROPIA")
        reportar_transferencia(self.contrato_ajeno, Decimal("999.00"), date(2026, 3, 9), "OP-AJENA")
        respuesta = self.client.get(reverse("portal:pagos"))
        self.assertContains(respuesta, "OP-PROPIA")
        self.assertNotContains(respuesta, "OP-AJENA")

    # CA-I10
    def test_mis_reclamos_solo_propios(self):
        crear_reclamo(self.contrato, "Canilla rota", date(2026, 6, 1), self.usuario)
        crear_reclamo(self.contrato_ajeno, "Humedad ajena", date(2026, 6, 1), self.otro.usuario)
        respuesta = self.client.get(reverse("portal:reclamos"))
        self.assertContains(respuesta, "Canilla rota")
        self.assertNotContains(respuesta, "Humedad ajena")


class ReclamoPortalTests(PortalBase):
    # CA-I11
    def test_crea_reclamo_nuevo(self):
        respuesta = self.client.post(
            reverse("portal:reclamos"),
            {"contrato": self.contrato.pk, "descripcion": "Canilla del baño pierde agua"},
        )
        self.assertEqual(respuesta.status_code, 302)
        reclamo = Reclamo.objects.get()
        self.assertEqual(reclamo.estado, "nuevo")
        self.assertEqual(reclamo.contrato, self.contrato)
        self.assertEqual(reclamo.historial.get().responsable, self.usuario)


class EnlaceComprobanteTests(PortalBase):
    def setUp(self):
        super().setUp()
        from documentos.servicios import guardar_documento
        from cobranza.servicios import reportar_transferencia as reportar

        self.con = reportar(self.contrato, Decimal("100.00"), date(2026, 3, 9), "OP-CON")
        guardar_documento("comprobante_pago", SimpleUploadedFile("c.pdf", b"%PDF-1.4\n%%EOF\n"), self.usuario, pago=self.con)
        self.sin = reportar(self.contrato, Decimal("200.00"), date(2026, 3, 10), "OP-SIN")

    # CA-A11
    def test_pago_con_comprobante_tiene_enlace(self):
        from documentos.models import Documento
        from documentos.servicios import url_firmada

        respuesta = self.client.get(reverse("portal:pagos"))
        self.assertContains(respuesta, "Ver comprobante")
        enlace = url_firmada(Documento.objects.get(pago=self.con))
        self.assertContains(respuesta, enlace)
        self.assertEqual(self.client.get(enlace).status_code, 200)

    # CA-A11
    def test_pago_sin_comprobante_sin_enlace(self):
        respuesta = self.client.get(reverse("portal:pagos"))
        contenido = respuesta.content.decode()
        fila_sin = contenido.split("OP-SIN")[1].split("</tr>")[0]
        self.assertNotIn("/documentos/", fila_sin)
