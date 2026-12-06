from django.contrib import admin

from contratos.models import AjusteContrato, Contrato, Inquilino, Propietario, Propiedad


@admin.register(Propietario)
class PropietarioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "documento", "email", "telefono")
    search_fields = ("nombre", "documento")


@admin.register(Propiedad)
class PropiedadAdmin(admin.ModelAdmin):
    list_display = ("direccion", "propietario", "activa")
    list_filter = ("activa",)
    search_fields = ("direccion",)


@admin.register(Inquilino)
class InquilinoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "documento", "email", "telefono", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "documento")


@admin.register(Contrato)
class ContratoAdmin(admin.ModelAdmin):
    list_display = ("propiedad", "inquilino", "fecha_inicio", "fecha_fin", "cuota_inicial")
    list_filter = ("fecha_inicio",)


@admin.register(AjusteContrato)
class AjusteContratoAdmin(admin.ModelAdmin):
    list_display = ("contrato", "fecha_vigencia", "importe_anterior", "importe_nuevo", "porcentaje")
