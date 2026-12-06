from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Sum
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from cobranza.calculos import estado_cuota
from cobranza.models import Cuota, Pago
from cobranza.servicios import (
    OperacionDuplicada,
    PagoInvalido,
    con_pagado,
    desglose_deuda,
    reportar_transferencia,
    tasa_mora,
)
from contratos.models import Contrato, Inquilino
from documentos.models import Documento
from documentos.servicios import DocumentoInvalido, guardar_documento, url_firmada, validar_archivo
from portal.forms import ReclamoPortalForm, ReportarPagoForm
from reclamos.models import Reclamo
from reclamos.servicios import ReclamoInvalido, crear_reclamo


def _destino(usuario) -> str:
    """El personal de la inmobiliaria trabaja en el panel; el inquilino, en su portal."""
    return reverse("panel:inicio") if usuario.is_staff else reverse("portal:inicio")


class IngresoView(LoginView):
    template_name = "portal/login.html"
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        return _destino(self.request.user)


def inicio_sitio(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return redirect(_destino(request.user))


def _inquilino(request) -> Inquilino:
    """Devuelve el inquilino vinculado al usuario; sin vínculo, 403 (CA-I02)."""
    try:
        return request.user.inquilino
    except Inquilino.DoesNotExist:
        raise PermissionDenied


def _soles(importe: Decimal) -> str:
    return f"S/ {importe:,.2f}"


def _contexto(inquilino, seccion: str, **extra) -> dict:
    """Datos comunes a todas las pantallas del portal: quién es y qué unidad ocupa."""
    hoy = timezone.localdate()
    contratos = list(Contrato.objects.filter(inquilino=inquilino).select_related("propiedad").order_by("-fecha_inicio"))
    vigente = next((c for c in contratos if c.estado_en(hoy) == "vigente"), contratos[0] if contratos else None)
    return {"inquilino": inquilino, "contrato": vigente, "contratos": contratos, "seccion": seccion, "hoy": hoy, **extra}


def _cuotas(inquilino):
    """Cuotas del inquilino con saldo y estado al día de hoy, de la más reciente a la más antigua."""
    hoy = timezone.localdate()
    filas = []
    qs = con_pagado(Cuota.objects.filter(contrato__inquilino=inquilino).select_related("contrato__propiedad"))
    for cuota in qs.order_by("-anio", "-mes"):
        filas.append({
            "cuota": cuota,
            "saldo": cuota.importe - cuota.pagado,
            "estado": estado_cuota(cuota.importe, cuota.pagado, hoy, cuota.fecha_vencimiento),
        })
    return filas


@login_required
def inicio(request):
    inquilino = _inquilino(request)
    filas = _cuotas(inquilino)
    abiertas = [f for f in filas if f["saldo"] > 0]
    saldo_total = sum((f["saldo"] for f in abiertas), Decimal("0"))
    proxima = min(abiertas, key=lambda f: f["cuota"].fecha_vencimiento) if abiertas else None
    return render(request, "portal/inicio.html", _contexto(
        inquilino, "inicio",
        cuotas=filas[:12],
        cuotas_abiertas=abiertas,
        proxima=proxima,
        saldo_total=saldo_total,
        saldo_texto=_soles(saldo_total),
        mora=desglose_deuda(Contrato.objects.filter(inquilino=inquilino), timezone.localdate(), tasa_mora())["mora"],
        en_validacion=Pago.objects.filter(contrato__inquilino=inquilino, estado="reportado").count(),
        reclamos=Reclamo.objects.filter(contrato__inquilino=inquilino).order_by("-creado")[:3],
        cuenta=settings.INMOBILIARIA_CUENTA,
    ))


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
    return render(request, "portal/pagos.html", _contexto(inquilino, "pagos", filas=filas))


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
                form.add_error("contrato", "Elige uno de tus contratos.")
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
                        messages.success(
                            request,
                            f"Comprobante registrado: operación N.º {pago.numero_operacion} por {_soles(pago.importe)}. "
                            "Queda pendiente de validación hasta que la inmobiliaria confirme la acreditación.",
                        )
                        return redirect("portal:pagos")
                    except OperacionDuplicada:
                        form.add_error("numero_operacion", "Ese número de operación ya fue reportado.")
                    except PagoInvalido as error:
                        form.add_error("importe", str(error))
    else:
        form = ReportarPagoForm()

    abiertas = [f for f in _cuotas(inquilino) if f["saldo"] > 0]
    saldo_total = sum((f["saldo"] for f in abiertas), Decimal("0"))
    # Lo ya reportado aún no baja el saldo (RN-12), pero no hay que volver a transferirlo.
    en_validacion = Pago.objects.filter(contrato__inquilino=inquilino, estado="reportado").aggregate(
        total=Sum("importe")
    )["total"] or Decimal("0")
    return render(request, "portal/reportar.html", _contexto(
        inquilino, "reportar",
        form=form,
        saldo_total=saldo_total,
        en_validacion=en_validacion,
        por_transferir=max(saldo_total - en_validacion, Decimal("0")),
        cuota_mas_antigua=abiertas[-1]["cuota"] if abiertas else None,
        cuenta=settings.INMOBILIARIA_CUENTA,
        cci=settings.INMOBILIARIA_CCI,
        titular=settings.INMOBILIARIA_NOMBRE,
        ruc=settings.INMOBILIARIA_RUC,
    ))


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
                form.add_error("contrato", "Elige uno de tus contratos.")
            else:
                try:
                    crear_reclamo(contrato, form.cleaned_data["descripcion"], timezone.localdate(), request.user)
                    messages.success(request, "Reclamo registrado. La inmobiliaria te informará cada cambio de estado aquí.")
                    return redirect("portal:reclamos")
                except ReclamoInvalido as error:
                    form.add_error(None, str(error))
    else:
        form = ReclamoPortalForm()
    lista = Reclamo.objects.filter(contrato__inquilino=inquilino).select_related("propiedad").order_by("-creado")
    return render(request, "portal/reclamos.html", _contexto(inquilino, "reclamos", form=form, reclamos=lista))
