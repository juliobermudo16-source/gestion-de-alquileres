import os
import shutil
import tempfile
import time
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from cobranza.models import Pago
from cobranza.servicios import generar_cuotas_periodo
from contratos.models import Inquilino, Propietario, Propiedad
from contratos.servicios import registrar_contrato
from documentos.models import ArchivoGuardado, Documento
from documentos.servicios import DocumentoInvalido, guardar_documento, url_firmada, validar_archivo
from documentos.storage import AlmacenEnBase
from datetime import date
from decimal import Decimal

PDF = b"%PDF-1.4\n% contenido de prueba\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
EJECUTABLE = b"MZ\x90\x00" + b"\x00" * 16

Usuario = get_user_model()


def archivo(nombre, contenido):
    return SimpleUploadedFile(nombre, contenido)


class Base(TestCase):
    def setUp(self):
        self.carpeta = tempfile.mkdtemp()
        self.override = override_settings(PRIVATE_MEDIA_ROOT=self.carpeta)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.carpeta, True)

        propietario = Propietario.objects.create(nombre="R. Soto", documento="10455667")
        propiedad = Propiedad.objects.create(direccion="Depto 2B", propietario=propietario)
        self.usuario = Usuario.objects.create_user(username="rivas")
        self.inquilino = Inquilino.objects.create(nombre="M. Rivas", documento="30111222", usuario=self.usuario)
        self.contrato = registrar_contrato(
            propiedad, self.inquilino,
            fecha_inicio=date(2026, 1, 1), fecha_fin=date(2027, 12, 31),
            cuota_inicial=Decimal("1000.00"), porcentaje_ajuste=Decimal("0"),
        )
        self.staff = Usuario.objects.create_superuser("admin", "admin@example.test", "clave-de-prueba")

        otro_usuario = Usuario.objects.create_user(username="paz")
        Inquilino.objects.create(nombre="L. Paz", documento="30333444", usuario=otro_usuario)
        self.otro_usuario = otro_usuario

        self.documento = guardar_documento("contrato", archivo("contrato.pdf", PDF), self.staff, contrato=self.contrato)


class ValidacionTests(Base):
    # CA-A02
    def test_acepta_tipos_permitidos(self):
        for nombre, contenido in (("a.pdf", PDF), ("b.png", PNG), ("c.jpg", JPG)):
            with self.subTest(nombre=nombre):
                validar_archivo(archivo(nombre, contenido))

    # CA-A02
    def test_rechaza_tipo_disfrazado(self):
        with self.assertRaises(DocumentoInvalido):
            validar_archivo(archivo("factura.pdf", EJECUTABLE))

    # CA-A03
    def test_rechaza_mayor_a_5mb(self):
        grande = b"%PDF-" + b"0" * (5 * 1024 * 1024)
        with self.assertRaises(DocumentoInvalido):
            validar_archivo(archivo("grande.pdf", grande))


class AlmacenamientoTests(Base):
    # CA-A01
    def test_fuera_de_carpeta_publica(self):
        ruta = self.documento.archivo.path
        self.assertTrue(ruta.startswith(self.carpeta))
        if settings.MEDIA_ROOT:
            self.assertFalse(ruta.startswith(str(settings.MEDIA_ROOT)))


class DescargaTests(Base):
    def setUp(self):
        super().setUp()
        self.cliente_dueno = Client()
        self.cliente_dueno.force_login(self.usuario)

    # CA-A04
    def test_dueno_descarga(self):
        respuesta = self.cliente_dueno.get(url_firmada(self.documento))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("attachment", respuesta["Content-Disposition"])
        self.assertEqual(b"".join(respuesta.streaming_content), PDF)

    # CA-A05
    def test_url_vencida_404(self):
        url = url_firmada(self.documento)
        futuro = time.time() + 6 * 60
        with mock.patch("django.core.signing.time.time", return_value=futuro):
            self.assertEqual(self.cliente_dueno.get(url).status_code, 404)

    # CA-A06
    def test_otro_inquilino_404(self):
        cliente = Client()
        cliente.force_login(self.otro_usuario)
        self.assertEqual(cliente.get(url_firmada(self.documento)).status_code, 404)

    # CA-A07
    def test_sin_sesion_redirige(self):
        respuesta = Client().get(url_firmada(self.documento))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("/cuenta/ingresar/", respuesta["Location"])

    # CA-A08
    def test_firma_alterada_404(self):
        url = url_firmada(self.documento)
        alterada = url[:-2] + ("A" if url[-2] != "A" else "B") + url[-1]
        self.assertEqual(self.cliente_dueno.get(alterada).status_code, 404)

    # CA-A09
    def test_staff_descarga(self):
        cliente = Client()
        cliente.force_login(self.staff)
        self.assertEqual(cliente.get(url_firmada(self.documento)).status_code, 200)


class ComprobanteEnPortalTests(Base):
    def setUp(self):
        super().setUp()
        generar_cuotas_periodo(2026, 3)
        self.cliente_dueno = Client()
        self.cliente_dueno.force_login(self.usuario)

    def datos(self, **extra):
        datos = {
            "contrato": self.contrato.pk,
            "importe": "1000.00",
            "fecha": "2026-03-09",
            "numero_operacion": "OP-9001",
            "comprobante": archivo("comprobante.pdf", PDF),
        }
        datos.update(extra)
        return datos

    # CA-A10
    def test_sin_comprobante_no_crea_pago(self):
        datos = self.datos()
        del datos["comprobante"]
        respuesta = self.cliente_dueno.post(reverse("portal:reportar"), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.context["form"].errors)
        self.assertFalse(Pago.objects.filter(numero_operacion="OP-9001").exists())

    # CA-A10
    def test_con_comprobante_vincula(self):
        respuesta = self.cliente_dueno.post(reverse("portal:reportar"), self.datos(
            comprobante=archivo("comprobante.jpg", JPG)
        ))
        self.assertEqual(respuesta.status_code, 302)
        pago = Pago.objects.get(numero_operacion="OP-9001")
        documento = Documento.objects.get(pago=pago)
        self.assertEqual(documento.tipo, "comprobante_pago")
        self.assertEqual(documento.subido_por, self.usuario)

    # CA-A10
    def test_comprobante_invalido_no_crea_pago(self):
        respuesta = self.cliente_dueno.post(reverse("portal:reportar"), self.datos(
            comprobante=archivo("comprobante.pdf", EJECUTABLE)
        ))
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Pago.objects.filter(numero_operacion="OP-9001").exists())


class AlmacenEnBaseTests(Base):
    """En el despliegue gratuito los documentos viven en la base, no en el disco."""

    def setUp(self):
        super().setUp()
        parche = mock.patch.object(Documento._meta.get_field("archivo"), "storage", AlmacenEnBase())
        parche.start()
        self.addCleanup(parche.stop)
        self.en_base = guardar_documento("contrato", archivo("otro.pdf", PDF), self.staff, contrato=self.contrato)

    def test_guarda_el_contenido_en_la_base(self):
        guardado = ArchivoGuardado.objects.get(nombre=self.en_base.archivo.name)
        self.assertEqual(bytes(guardado.contenido), PDF)
        self.assertFalse(os.path.exists(os.path.join(self.carpeta, self.en_base.archivo.name)))

    def test_se_descarga_igual(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(url_firmada(Documento.objects.get(pk=self.en_base.pk)))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(b"".join(respuesta.streaming_content), PDF)
        self.assertEqual(respuesta["Content-Length"], str(len(PDF)))

    def test_no_tiene_url_directa(self):
        with self.assertRaises(ValueError):
            self.en_base.archivo.url

    def test_borrar(self):
        self.en_base.archivo.storage.delete(self.en_base.archivo.name)
        self.assertFalse(ArchivoGuardado.objects.exists())
