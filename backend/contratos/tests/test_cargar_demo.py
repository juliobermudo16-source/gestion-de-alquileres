import io
import os
import shutil
import tempfile
from unittest import mock

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from cobranza.models import Cuota, Pago
from contratos.models import Contrato, Propiedad


class CargarDemoTests(TestCase):
    def setUp(self):
        # La prueba no depende de un DEMO_PASSWORD que haya en la terminal.
        entorno = mock.patch.dict(os.environ)
        entorno.start()
        self.addCleanup(entorno.stop)
        os.environ.pop("DEMO_PASSWORD", None)
        self.almacen = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.almacen, ignore_errors=True)

    def test_carga_datos_y_usuarios(self):
        with override_settings(DEBUG=True, PRIVATE_MEDIA_ROOT=self.almacen):
            call_command("cargar_demo", stdout=io.StringIO())
        self.assertEqual(Contrato.objects.count(), 3)
        self.assertTrue(Cuota.objects.exists())
        self.assertTrue(Pago.objects.filter(estado="reportado").exists())
        self.assertTrue(User.objects.get(username="demo-admin").is_staff)
        self.assertTrue(User.objects.get(username="demo-inquilino").inquilino)

    def test_publicado_exige_una_contrasena_propia(self):
        for entorno in ({}, {"DEMO_PASSWORD": "corta"}):
            with (
                self.subTest(entorno=entorno),
                mock.patch.dict(os.environ, entorno),
                override_settings(DEBUG=False),
                self.assertRaises(CommandError),
            ):
                call_command("cargar_demo")
        self.assertFalse(User.objects.exists())

    def test_publicado_usa_la_contrasena_del_entorno(self):
        with (
            mock.patch.dict(os.environ, {"DEMO_PASSWORD": "una-clave-larga-de-prueba"}),
            override_settings(DEBUG=False, PRIVATE_MEDIA_ROOT=self.almacen),
        ):
            call_command("cargar_demo", stdout=io.StringIO())
        self.assertTrue(User.objects.get(username="demo-admin").check_password("una-clave-larga-de-prueba"))

    def test_si_vacia_no_falla_ni_duplica(self):
        with override_settings(DEBUG=True, PRIVATE_MEDIA_ROOT=self.almacen):
            call_command("cargar_demo", stdout=io.StringIO())
            call_command("cargar_demo", "--si-vacia", stdout=io.StringIO())
        self.assertEqual(Propiedad.objects.count(), 4)

    def test_no_pisa_una_base_con_datos(self):
        with override_settings(DEBUG=True, PRIVATE_MEDIA_ROOT=self.almacen):
            call_command("cargar_demo", stdout=io.StringIO())
            with self.assertRaises(CommandError):
                call_command("cargar_demo")
        self.assertEqual(Propiedad.objects.count(), 4)
