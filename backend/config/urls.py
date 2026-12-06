"""Rutas del proyecto.

/                -> lleva al ingreso, al panel o al portal según quién entra
/cuenta/         -> ingreso y salida
/panel/          -> panel del administrador (personal de la inmobiliaria)
/portal/         -> portal del inquilino
/admin/          -> alta y edición de registros (Django admin)
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from cobranza import views as cobranza_views
from portal.views import IngresoView, inicio_sitio

admin.site.site_header = "RentaAndes · Registros"
admin.site.site_title = "RentaAndes"
admin.site.index_title = "Alta y edición de registros"
admin.site.site_url = "/panel/"

urlpatterns = [
    path('', inicio_sitio, name='inicio'),
    path('api/tareas/diarias/', cobranza_views.tarea_diaria),
    path('admin/', admin.site.urls),
    path('cuenta/ingresar/', IngresoView.as_view(), name='login'),
    path('cuenta/salir/', auth_views.LogoutView.as_view(), name='logout'),
    path('panel/', include('panel.urls')),
    path('portal/', include('portal.urls')),
    path('documentos/', include('documentos.urls')),
]
