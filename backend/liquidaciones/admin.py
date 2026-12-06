from django.contrib import admin, messages
from django.http import HttpResponse

from liquidaciones.models import Gasto, Liquidacion
from liquidaciones.pdf import generar_pdf_liquidacion
from liquidaciones.servicios import LiquidacionInvalida


@admin.register(Gasto)
class GastoAdmin(admin.ModelAdmin):
    list_display = ("propiedad", "fecha", "concepto", "importe")
    list_filter = ("fecha",)


@admin.action(description="Descargar PDF de la liquidación")
def descargar_pdf(modeladmin, request, queryset):
    """Entrega el PDF de una sola liquidación aprobada o publicada (RF-19, CA-P07, CA-P08)."""
    if queryset.count() != 1:
        modeladmin.message_user(request, "Elige una sola liquidación para descargar el PDF.", messages.ERROR)
        return None
    liquidacion = queryset.get()
    try:
        contenido = generar_pdf_liquidacion(liquidacion)
    except LiquidacionInvalida:
        modeladmin.message_user(
            request, "Solo se descarga el PDF de una liquidación aprobada o publicada.", messages.ERROR
        )
        return None
    respuesta = HttpResponse(contenido, content_type="application/pdf")
    nombre = f"liquidacion-{liquidacion.anio}-{liquidacion.mes:02d}-{liquidacion.propietario_id}.pdf"
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta


@admin.register(Liquidacion)
class LiquidacionAdmin(admin.ModelAdmin):
    """Los importes los calcula generar_liquidacion; aquí no se escriben a mano (RN-10)."""

    list_display = ("propietario", "anio", "mes", "total_cobrado", "total_gastos", "honorarios", "neto", "estado")
    list_filter = ("estado", "anio", "mes")
    actions = [descargar_pdf]
    readonly_fields = ("total_cobrado", "total_gastos", "honorarios", "neto", "estado")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return obj is None or obj.estado == "borrador"

    def has_delete_permission(self, request, obj=None):
        return obj is None or obj.estado == "borrador"

    def delete_queryset(self, request, queryset):
        # El borrado masivo usa queryset.delete() y saltaría el bloqueo del modelo: solo borradores.
        bloqueadas = queryset.exclude(estado="borrador").count()
        if bloqueadas:
            self.message_user(
                request, f"{bloqueadas} liquidación(es) aprobada(s) o publicada(s) no se borraron.", messages.WARNING
            )
        queryset.filter(estado="borrador").delete()
