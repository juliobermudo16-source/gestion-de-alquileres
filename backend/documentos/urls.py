from django.urls import path

from documentos import views

app_name = "documentos"

urlpatterns = [
    path("<str:token>/", views.descargar, name="descargar"),
]
