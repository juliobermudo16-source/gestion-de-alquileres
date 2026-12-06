from django.contrib import admin
from django.test import TestCase

from contratos.models import Contrato, Inquilino, Propietario, Propiedad


class AdminRegistroTests(TestCase):
    # C-08
    def test_modelos_registrados(self):
        for modelo in (Propietario, Propiedad, Inquilino, Contrato):
            self.assertIn(modelo, admin.site._registry, modelo.__name__)
