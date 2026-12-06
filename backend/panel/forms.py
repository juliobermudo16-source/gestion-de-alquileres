from decimal import Decimal

from django import forms


class PeriodoForm(forms.Form):
    anio = forms.IntegerField(min_value=2000, max_value=2100)
    mes = forms.IntegerField(min_value=1, max_value=12)


class PagoEfectivoForm(forms.Form):
    importe = forms.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"), label="Importe recibido (PEN)")
    fecha = forms.DateField(label="Fecha de cobro", widget=forms.DateInput(attrs={"type": "date"}))


class AjusteForm(forms.Form):
    fecha_vigencia = forms.DateField(label="Vigencia del ajuste", widget=forms.DateInput(attrs={"type": "date"}))
