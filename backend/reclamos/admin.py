from django.contrib import admin

from reclamos.models import HistorialReclamo, Reclamo


class HistorialInline(admin.TabularInline):
    model = HistorialReclamo
    extra = 0
    readonly_fields = ("estado_anterior", "estado_nuevo", "responsable", "fecha")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Reclamo)
class ReclamoAdmin(admin.ModelAdmin):
    list_display = ("pk", "propiedad", "contrato", "fecha", "estado")
    list_filter = ("estado", "fecha")
    readonly_fields = ("estado",)
    inlines = [HistorialInline]
