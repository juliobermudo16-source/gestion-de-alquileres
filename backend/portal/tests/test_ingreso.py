from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

Usuario = get_user_model()


class IngresoTests(TestCase):
    def setUp(self):
        self.usuario = Usuario.objects.create_user(username="rivas", password="clave-de-prueba-123")
        self.url = reverse("login")

    # CA-N01, CA-N05
    def test_formulario_limpio_y_con_csrf(self):
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'name="username"')
        self.assertContains(respuesta, 'name="password"')
        self.assertContains(respuesta, "Ingresar")
        self.assertContains(respuesta, "csrfmiddlewaretoken")
        self.assertNotContains(respuesta, 'value="••••••••"')
        self.assertNotContains(respuesta, 'value="clave-de-prueba-123"')

    # CA-N02
    def test_credenciales_incorrectas(self):
        respuesta = self.client.post(self.url, {"username": "rivas", "password": "otra-clave"})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Usuario o contraseña incorrectos")
        self.assertNotIn("_auth_user_id", self.client.session)

    # CA-N03
    def test_redirige_al_portal(self):
        respuesta = self.client.post(self.url, {"username": "rivas", "password": "clave-de-prueba-123"})
        self.assertRedirects(respuesta, "/portal/", fetch_redirect_response=False)

    # El personal de la inmobiliaria entra al panel, no a un 403 del portal
    def test_personal_va_al_panel(self):
        self.usuario.is_staff = True
        self.usuario.save()
        respuesta = self.client.post(self.url, {"username": "rivas", "password": "clave-de-prueba-123"})
        self.assertRedirects(respuesta, "/panel/", fetch_redirect_response=False)

    def test_raiz_segun_quien_entra(self):
        self.assertRedirects(self.client.get("/"), self.url, fetch_redirect_response=False)
        self.client.force_login(self.usuario)
        self.assertRedirects(self.client.get("/"), "/portal/", fetch_redirect_response=False)
        self.usuario.is_staff = True
        self.usuario.save()
        self.assertRedirects(self.client.get("/"), "/panel/", fetch_redirect_response=False)

    def test_salir_vuelve_al_ingreso(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(reverse("logout"))
        self.assertRedirects(respuesta, self.url, fetch_redirect_response=False)

    # CA-N04
    def test_sin_elementos_de_prototipo(self):
        respuesta = self.client.get(self.url)
        for texto in ("Perfil de acceso", "Acceso directo", "No soy un robot", "Estados de vista", "Recuperar acceso"):
            with self.subTest(texto=texto):
                self.assertNotContains(respuesta, texto)
