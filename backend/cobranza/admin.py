from django.contrib import admin, messages

from cobranza.models import Cuota, EjecucionTarea, Pago
from cobranza.servicios import PagoInvalido, anular_pago, confirmar_pago, rechazar_pago


class SoloLectura:
    """Los registros de cobranza cambian solo por los casos de uso, nunca editándolos a mano."""

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Cuota)
class CuotaAdmin(SoloLectura, admin.ModelAdmin):
    list_display = ("contrato", "anio", "mes", "importe", "fecha_vencimiento", "estado")
    list_filter = ("estado", "anio", "mes")
    search_fields = ("contrato__inquilino__nombre", "contrato__propiedad__direccion")


def _aplicar_a_seleccion(modeladmin, request, queryset, servicio, etiqueta):
    hechos = 0
    for pago in queryset:
        try:
            servicio(pago)
            hechos += 1
        except PagoInvalido as error:
            modeladmin.message_user(request, f"Pago {pago.pk}: {error}", messages.ERROR)
    if hechos:
        modeladmin.message_user(request, f"{hechos} pago(s) {etiqueta}.", messages.SUCCESS)


@admin.action(description="Confirmar pagos reportados")
def confirmar(modeladmin, request, queryset):
    _aplicar_a_seleccion(modeladmin, request, queryset, confirmar_pago, "confirmados")


@admin.action(description="Rechazar pagos reportados")
def rechazar(modeladmin, request, queryset):
    _aplicar_a_seleccion(modeladmin, request, queryset, rechazar_pago, "rechazados")


@admin.action(description="Anular pagos confirmados")
def anular(modeladmin, request, queryset):
    _aplicar_a_seleccion(modeladmin, request, queryset, anular_pago, "anulados")


@admin.register(Pago)
class PagoAdmin(SoloLectura, admin.ModelAdmin):
    list_display = ("pk", "contrato", "medio", "numero_operacion", "importe", "fecha", "estado")
    list_filter = ("estado", "medio")
    search_fields = ("numero_operacion", "contrato__inquilino__nombre")
    actions = [confirmar, rechazar, anular]


@admin.register(EjecucionTarea)
class EjecucionTareaAdmin(SoloLectura, admin.ModelAdmin):
    list_display = ("nombre", "fecha", "ejecutada_en")
