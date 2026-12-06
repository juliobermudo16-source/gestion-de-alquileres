from decimal import Decimal

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from cobranza.models import Cuota, Pago
from cobranza.servicios import OperacionDuplicada, reportar_transferencia, saldo_cuota
from contratos.models import Contrato, Inquilino
from documentos.models import Documento
from documentos.servicios import DocumentoInvalido, guardar_documento, url_firmada, validar_archivo
from portal.forms import ReclamoPortalForm, ReportarPagoForm
from reclamos.models import Reclamo
from reclamos.servicios import ReclamoInvalido, crear_reclamo


def _inquilino(request) -> Inquilino:
    """Devuelve el inquilino vinculado al usuario; sin vínculo, 403 (CA-I02)."""
    try:
        return request.user.inquilino
    except Inquilino.DoesNotExist:
        raise PermissionDenied


class IngresoView(LoginView):
    """Ingreso del portal. Un administrador sin inquilino vinculado va al admin, no a un 403."""

    template_name = "portal/login.html"

    def get_default_redirect_url(self):
        usuario = self.request.user
        if usuario.is_staff and not Inquilino.objects.filter(usuario=usuario).exists():
            return reverse("admin:index")
        return super().get_default_redirect_url()


def _soles(importe: Decimal) -> str:
    return f"S/ {importe:,.2f}"


@login_required
def inicio(request):
    inquilino = _inquilino(request)
    contratos = Contrato.objects.filter(inquilino=inquilino)
    abiertas = []
    saldo_total = Decimal("0")
    for cuota in Cuota.objects.filter(contrato__in=contratos).select_related("contrato__propiedad").order_by("anio", "mes"):
        saldo = saldo_cuota(cuota)
        if saldo > 0:
            abiertas.append({"cuota": cuota, "saldo": saldo})
            saldo_total += saldo
    return render(request, "portal/inicio.html", {
        "inquilino": inquilino,
        "cuotas_abiertas": abiertas,
        "saldo_total": saldo_total,
        "saldo_texto": _soles(saldo_total),
        "cuenta": settings.INMOBILIARIA_CUENTA,
    })


@login_required
def pagos(request):
    inquilino = _inquilino(request)
    lista = list(Pago.objects.filter(contrato__inquilino=inquilino).order_by("-fecha", "-pk"))
    comprobantes = {
        documento.pago_id: documento
        for documento in Documento.objects.filter(pago__in=lista, tipo="comprobante_pago")
    }
    filas = [
        {"pago": pago, "comprobante_url": url_firmada(comprobantes[pago.pk]) if pago.pk in comprobantes else None}
        for pago in lista
    ]
    return render(request, "portal/pagos.html", {"filas": filas})


@login_required
def reportar(request):
    inquilino = _inquilino(request)
    contratos = Contrato.objects.filter(inquilino=inquilino)
    if request.method == "POST":
        form = ReportarPagoForm(request.POST, request.FILES)
        if form.is_valid():
            cid = form.cleaned_data["contrato"]
            if Contrato.objects.filter(pk=cid).exclude(inquilino=inquilino).exists():
                raise Http404  # RNF-08: no se revela si el contrato es ajeno
            contrato = contratos.filter(pk=cid).first()
            comprobante = form.cleaned_data["comprobante"]
            if contrato is None:
                form.add_error("contrato", "Elegí uno de tus contratos.")
            else:
                try:
                    validar_archivo(comprobante)
                except DocumentoInvalido as error:
                    form.add_error("comprobante", str(error))
                else:
                    try:
                        with transaction.atomic():
                            pago = reportar_transferencia(
                                contrato,
                                form.cleaned_data["importe"],
                                form.cleaned_data["fecha"],
                                form.cleaned_data["numero_operacion"],
                            )
                            guardar_documento("comprobante_pago", comprobante, request.user, pago=pago)
                        return redirect("portal:pagos")
                    except OperacionDuplicada:
                        form.add_error("numero_operacion", "Ese número de operación ya fue reportado.")
    else:
        form = ReportarPagoForm()
    return render(request, "portal/reportar.html", {"form": form, "contratos": contratos})


@login_required
def reclamos(request):
    inquilino = _inquilino(request)
    contratos = Contrato.objects.filter(inquilino=inquilino)
    if request.method == "POST":
        form = ReclamoPortalForm(request.POST)
        if form.is_valid():
            cid = form.cleaned_data["contrato"]
            if Contrato.objects.filter(pk=cid).exclude(inquilino=inquilino).exists():
                raise Http404
            contrato = contratos.filter(pk=cid).first()
            if contrato is None:
                form.add_error("contrato", "Elegí uno de tus contratos.")
            else:
                try:
                    crear_reclamo(contrato, form.cleaned_data["descripcion"], timezone.localdate(), request.user)
                    return redirect("portal:reclamos")
                except ReclamoInvalido as error:
                    form.add_error(None, str(error))
    else:
        form = ReclamoPortalForm()
    lista = Reclamo.objects.filter(contrato__inquilino=inquilino).order_by("-creado")
    return render(request, "portal/reclamos.html", {"form": form, "reclamos": lista, "contratos": contratos})
