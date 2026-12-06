from django import forms
from django.contrib import admin

from contratos.models import AjusteContrato, Contrato, Inquilino, Propietario, Propiedad
from contratos.servicios import ContratoInvalido, validar_contrato


@admin.register(Propietario)
class PropietarioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "documento", "email", "telefono")
    search_fields = ("nombre", "documento")


@admin.register(Propiedad)
class PropiedadAdmin(admin.ModelAdmin):
    list_display = ("etiqueta", "direccion", "distrito", "propietario", "activa")
    list_filter = ("activa", "distrito")
    search_fields = ("nombre", "direccion", "distrito")


@admin.register(Inquilino)
class InquilinoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "documento", "email", "telefono", "usuario", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre", "documento")


class ContratoAdminForm(forms.ModelForm):
    """Aplica las mismas reglas que registrar_contrato (RF-05, RN-01) al crear o editar desde el admin."""

    class Meta:
        model = Contrato
        fields = "__all__"

    def clean(self):
        datos = super().clean()
        requeridos = ("propiedad", "inquilino", "fecha_inicio", "fecha_fin")
        if all(datos.get(campo) is not None for campo in requeridos):
            try:
                validar_contrato(
                    datos["propiedad"],
                    datos["inquilino"],
                    datos["fecha_inicio"],
                    datos["fecha_fin"],
                    datos.get("porcentaje_honorarios") or 0,
                    excluir_pk=self.instance.pk,
                )
            except ContratoInvalido as error:
                raise forms.ValidationError(str(error)) from error
        return datos


@admin.register(Contrato)
class ContratoAdmin(admin.ModelAdmin):
    form = ContratoAdminForm
    list_display = ("propiedad", "inquilino", "fecha_inicio", "fecha_fin", "cuota_inicial")
    list_filter = ("fecha_inicio",)
    search_fields = ("propiedad__nombre", "propiedad__direccion", "inquilino__nombre")


@admin.register(AjusteContrato)
class AjusteContratoAdmin(admin.ModelAdmin):
    """Solo lectura: los ajustes se registran desde la ficha del contrato y no se editan (RF-30)."""

    list_display = ("contrato", "fecha_vigencia", "importe_anterior", "importe_nuevo", "porcentaje")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
