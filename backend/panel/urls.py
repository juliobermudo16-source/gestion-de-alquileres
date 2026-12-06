from django.urls import path

from panel import views

app_name = "panel"

urlpatterns = [
    path("", views.inicio, name="inicio"),
    path("pagos/<int:pk>/confirmar/", views.pago_confirmar, name="pago_confirmar"),
    path("pagos/<int:pk>/rechazar/", views.pago_rechazar, name="pago_rechazar"),
    path("propiedades/", views.propiedades, name="propiedades"),
    path("contratos/", views.contratos, name="contratos"),
    path("contratos/<int:pk>/", views.contrato, name="contrato"),
    path("cuotas/", views.cuotas, name="cuotas"),
    path("cuotas/generar/", views.cuotas_generar, name="cuotas_generar"),
    path("cuotas/<int:cuota_pk>/pago-efectivo/", views.pago_efectivo, name="pago_efectivo"),
    path("inquilinos/", views.inquilinos, name="inquilinos"),
    path("inquilinos/<int:pk>/", views.inquilino, name="inquilino"),
    path("reclamos/<int:pk>/avanzar/", views.reclamo_avanzar, name="reclamo_avanzar"),
    path("liquidaciones/", views.liquidaciones, name="liquidaciones"),
    path("liquidaciones/generar/", views.liquidacion_generar, name="liquidacion_generar"),
    path("liquidaciones/<int:pk>/pdf/", views.liquidacion_pdf, name="liquidacion_pdf"),
    path("liquidaciones/<int:pk>/<slug:accion>/", views.liquidacion_estado, name="liquidacion_estado"),
]
