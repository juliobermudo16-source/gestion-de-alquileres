from django.urls import path

from portal import views

app_name = "portal"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("reportar/", views.reportar, name="reportar"),
    path("pagos/", views.pagos, name="pagos"),
    path("reclamos/", views.reclamos, name="reclamos"),
]
