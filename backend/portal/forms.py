from django import forms


class ReportarPagoForm(forms.Form):
    contrato = forms.IntegerField()
    importe = forms.DecimalField(max_digits=14, decimal_places=2, min_value=0.01)
    fecha = forms.DateField()
    numero_operacion = forms.CharField(max_length=50)
    comprobante = forms.FileField()


class ReclamoPortalForm(forms.Form):
    contrato = forms.IntegerField()
    descripcion = forms.CharField(widget=forms.Textarea)
