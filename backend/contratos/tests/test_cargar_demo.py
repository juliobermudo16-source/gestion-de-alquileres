import io
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from cobranza.models import Cuota, Pago
from contratos.models import Contrato, Propiedad


class CargarDemoTests(TestCase):
    def setUp(self):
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

    def test_no_corre_sin_debug(self):
        with override_settings(DEBUG=False), self.assertRaises(CommandError):
            call_command("cargar_demo")

    def test_no_pisa_una_base_con_datos(self):
        with override_settings(DEBUG=True, PRIVATE_MEDIA_ROOT=self.almacen):
            call_command("cargar_demo", stdout=io.StringIO())
            with self.assertRaises(CommandError):
                call_command("cargar_demo")
        self.assertEqual(Propiedad.objects.count(), 4)
