"""Panel del administrador (diseño RentaAndes de Stitch, pantallas 2 a 6 y 9).

Las vistas solo leen datos y llaman a los casos de uso de cada app: no hay reglas de negocio aquí.
"""

from datetime import date, timedelta
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from cobranza.calculos import ajustar_importe, estado_cuota
from cobranza.models import Cuota, Pago
from cobranza.servicios import (
    PagoInvalido,
    actualizar_estados,
    con_pagado,
    confirmar_pago,
    desglose_deuda,
    generar_cuotas_periodo,
    importe_vigente,
    mora_cuota,
    rechazar_pago,
    registrar_ajuste,
    registrar_pago_efectivo,
    tasa_mora,
)
from contratos.models import Contrato, Inquilino, Propietario, Propiedad
from documentos.models import Documento
from documentos.servicios import url_firmada
from liquidaciones.models import Liquidacion, LiquidacionInmutable
from liquidaciones.pdf import generar_pdf_liquidacion
from liquidaciones.servicios import (
    LiquidacionInvalida,
    aprobar_liquidacion,
    detalle_liquidacion,
    generar_liquidacion,
    publicar_liquidacion,
)
from panel.forms import AjusteForm, PagoEfectivoForm, PeriodoForm
from reclamos.models import Reclamo
from reclamos.servicios import ORDEN_ESTADOS, ReclamoInvalido, cambiar_estado


def personal_requerido(vista):
    """Solo el personal de la inmobiliaria (is_staff). Sin sesión, va al ingreso; un inquilino recibe 403."""

    @login_required
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return vista(request, *args, **kwargs)

    return envoltura


def _volver(request, por_defecto: str):
    """Redirige a `siguiente` si es una URL de este sitio; si no, a la ruta por defecto."""
    siguiente = request.POST.get("siguiente") or request.GET.get("siguiente")
    if siguiente and url_has_allowed_host_and_scheme(siguiente, {request.get_host()}, request.is_secure()):
        return redirect(siguiente)
    return redirect(por_defecto)


def _contrato_vigente(contratos, hoy: date):
    return next((c for c in contratos if c.estado_en(hoy) == "vigente"), None)


def _filas_cuotas(cuotas, hoy: date, tasa: Decimal):
    """Saldo, estado al día de hoy y mora de cada cuota. `cuotas` debe venir de con_pagado()."""
    filas = []
    for cuota in cuotas:
        saldo = cuota.importe - cuota.pagado
        mora = mora_cuota(saldo, cuota.fecha_vencimiento, hoy, tasa)
        dias = (hoy - cuota.fecha_vencimiento).days if hoy > cuota.fecha_vencimiento else 0
        filas.append({
            "cuota": cuota,
            "saldo": saldo,
            "estado": estado_cuota(cuota.importe, cuota.pagado, hoy, cuota.fecha_vencimiento),
            "mora": mora,
            "exigible": saldo + mora if saldo > 0 else Decimal("0"),
            "texto_atraso": f"Vencida ({dias} día{'s' if dias != 1 else ''})",
        })
    return filas


# ---------------------------------------------------------------- 2. Panel del administrador

@personal_requerido
def inicio(request):
    hoy = timezone.localdate()
    tasa = tasa_mora()

    cuotas_mes = list(con_pagado(Cuota.objects.filter(anio=hoy.year, mes=hoy.month)))
    cobradas = sum(1 for c in cuotas_mes if c.pagado >= c.importe)
    cobrado_mes = Pago.objects.filter(
        estado="confirmado", fecha__year=hoy.year, fecha__month=hoy.month
    ).aggregate(total=Sum("importe"))["total"] or Decimal("0")

    vencidas_qs = con_pagado(
        Cuota.objects.filter(fecha_vencimiento__lt=hoy).select_related("contrato__propiedad", "contrato__inquilino")
    ).order_by("fecha_vencimiento")
    vencidas = [f for f in _filas_cuotas(vencidas_qs, hoy, tasa) if f["saldo"] > 0]
    saldo_mora = sum((f["exigible"] for f in vencidas), Decimal("0"))
    contratos_con_atraso = len({f["cuota"].contrato_id for f in vencidas})

    distrito = request.GET.get("distrito", "")
    buscar = request.GET.get("q", "").strip().lower()
    if distrito:
        vencidas = [f for f in vencidas if f["cuota"].contrato.propiedad.distrito == distrito]
    if buscar:
        vencidas = [
            f for f in vencidas
            if buscar in f"{f['cuota'].contrato.inquilino.nombre} {f['cuota'].contrato.propiedad.etiqueta} "
                         f"{f['cuota'].contrato.propiedad.direccion}".lower()
        ]

    activas = Propiedad.objects.filter(activa=True)
    alquiladas = activas.filter(contratos__fecha_inicio__lte=hoy, contratos__fecha_fin__gte=hoy).distinct().count()
    total_activas = activas.count()

    reportados = list(
        Pago.objects.filter(estado="reportado")
        .select_related("contrato__inquilino", "contrato__propiedad")
        .order_by("fecha", "pk")
    )
    comprobantes = {d.pago_id: d for d in Documento.objects.filter(pago__in=reportados, tipo="comprobante_pago")}
    cola = [
        {"pago": p, "comprobante_url": url_firmada(comprobantes[p.pk]) if p.pk in comprobantes else None}
        for p in reportados
    ]

    return render(request, "panel/inicio.html", {
        "seccion": "panel",
        "hoy": hoy,
        "cobrado_mes": cobrado_mes,
        "cuotas_mes": len(cuotas_mes),
        "cobradas": cobradas,
        "saldo_mora": saldo_mora,
        "contratos_con_atraso": contratos_con_atraso,
        "ocupacion": (Decimal(alquiladas) * 100 / total_activas) if total_activas else None,
        "alquiladas": alquiladas,
        "total_activas": total_activas,
        "cola": cola,
        "vencidas": vencidas,
        "distritos": Propiedad.objects.exclude(distrito="").values_list("distrito", flat=True).distinct().order_by("distrito"),
        "distrito": distrito,
        "q": request.GET.get("q", ""),
    })


@require_POST
@personal_requerido
def pago_confirmar(request, pk):
    pago = get_object_or_404(Pago, pk=pk)
    try:
        confirmar_pago(pago)
        messages.success(
            request, f"Comprobante confirmado: {pago.contrato.inquilino} por S/ {pago.importe:,.2f}. Se imputó a sus cuotas."
        )
    except PagoInvalido as error:
        messages.error(request, str(error))
    return _volver(request, reverse("panel:inicio"))


@require_POST
@personal_requerido
def pago_rechazar(request, pk):
    pago = get_object_or_404(Pago, pk=pk)
    try:
        rechazar_pago(pago)
        messages.warning(request, f"Comprobante rechazado: {pago.contrato.inquilino}, operación {pago.numero_operacion}.")
    except PagoInvalido as error:
        messages.error(request, str(error))
    return _volver(request, reverse("panel:inicio"))


# ---------------------------------------------------------------- 3. Propiedades

@personal_requerido
def propiedades(request):
    hoy = timezone.localdate()
    buscar = request.GET.get("q", "").strip()
    lista = Propiedad.objects.select_related("propietario").prefetch_related("contratos__inquilino").order_by("nombre", "direccion")
    if buscar:
        lista = lista.filter(Q(nombre__icontains=buscar) | Q(direccion__icontains=buscar) | Q(distrito__icontains=buscar))

    filas = []
    for propiedad in lista:
        contratos = sorted(propiedad.contratos.all(), key=lambda c: c.fecha_inicio)
        vigente = _contrato_vigente(contratos, hoy)
        filas.append({
            "propiedad": propiedad,
            "contrato": vigente,
            "estado": "alquilada" if vigente else "disponible",
            "renta": importe_vigente(vigente, hoy) if vigente else None,
            "ultimo_contrato": contratos[-1] if contratos else None,
        })

    elegida = None
    if filas:
        pedido = request.GET.get("p")
        elegida = next((f for f in filas if str(f["propiedad"].pk) == pedido), filas[0])

    return render(request, "panel/propiedades.html", {
        "seccion": "propiedades", "filas": filas, "elegida": elegida, "q": buscar,
    })


# ---------------------------------------------------------------- 4. Contratos

@personal_requerido
def contratos(request):
    hoy = timezone.localdate()
    buscar = request.GET.get("q", "").strip()
    lista = Contrato.objects.select_related("propiedad", "inquilino").order_by("-fecha_inicio")
    if buscar:
        lista = lista.filter(
            Q(inquilino__nombre__icontains=buscar) | Q(propiedad__nombre__icontains=buscar)
            | Q(propiedad__direccion__icontains=buscar)
        )
    filas = [{"contrato": c, "estado": c.estado_en(hoy), "importe": importe_vigente(c, hoy)} for c in lista]
    return render(request, "panel/contratos.html", {"seccion": "contratos", "filas": filas, "q": buscar})


def _aniversario(inicio: date, anios: int) -> date:
    try:
        return inicio.replace(year=inicio.year + anios)
    except ValueError:  # 29 de febrero
        return inicio.replace(year=inicio.year + anios, day=28)


def plazo_en_meses(inicio: date, fin: date) -> int:
    """Meses completos de vigencia, contando el último día incluido (01/01–31/12 son 12)."""
    hasta = fin + timedelta(days=1)
    meses = (hasta.year - inicio.year) * 12 + hasta.month - inicio.month
    return meses - 1 if hasta.day < inicio.day else meses


@personal_requerido
def contrato(request, pk):
    contrato = get_object_or_404(Contrato.objects.select_related("propiedad__propietario", "inquilino"), pk=pk)
    hoy = timezone.localdate()

    if request.method == "POST":
        form = AjusteForm(request.POST)
        if form.is_valid():
            fecha = form.cleaned_data["fecha_vigencia"]
            if not contrato.fecha_inicio < fecha <= contrato.fecha_fin:
                form.add_error("fecha_vigencia", "La vigencia del ajuste debe caer dentro del contrato.")
            else:
                try:
                    with transaction.atomic():
                        ajuste = registrar_ajuste(contrato, fecha)
                    messages.success(request, f"Ajuste registrado: la cuota pasa a S/ {ajuste.importe_nuevo:,.2f} desde el {fecha:%d/%m/%Y}.")
                    return redirect("panel:contrato", pk=contrato.pk)
                except IntegrityError:
                    form.add_error("fecha_vigencia", "Ya hay un ajuste con esa fecha de vigencia.")
    else:
        form = AjusteForm()

    ajustes = list(contrato.ajustes.all())
    fechas_ajustadas = {a.fecha_vigencia for a in ajustes}
    proximo = None
    anios = 1
    while (fecha := _aniversario(contrato.fecha_inicio, anios)) <= contrato.fecha_fin:
        if fecha > hoy and fecha not in fechas_ajustadas:
            proximo = {"fecha": fecha, "importe": ajustar_importe(importe_vigente(contrato, fecha), contrato.porcentaje_ajuste)}
            break
        anios += 1

    meses = plazo_en_meses(contrato.fecha_inicio, contrato.fecha_fin)
    return render(request, "panel/contrato.html", {
        "seccion": "contratos",
        "contrato": contrato,
        "estado": contrato.estado_en(hoy),
        "importe_actual": importe_vigente(contrato, hoy),
        "meses": meses,
        "ajustes": ajustes,
        "proximo": proximo,
        "form": form,
        "hoy": hoy,
    })


# ---------------------------------------------------------------- 5. Cuotas del mes

def _periodo(request, hoy: date):
    form = PeriodoForm(request.GET or None)
    if form.is_bound and form.is_valid():
        return form.cleaned_data["anio"], form.cleaned_data["mes"]
    return hoy.year, hoy.month


def _url_cuotas(anio: int, mes: int, **extra) -> str:
    parametros = "&".join(f"{k}={v}" for k, v in {"anio": anio, "mes": mes, **extra}.items())
    return f"{reverse('panel:cuotas')}?{parametros}"


@personal_requerido
def cuotas(request):
    hoy = timezone.localdate()
    anio, mes = _periodo(request, hoy)
    qs = con_pagado(
        Cuota.objects.filter(anio=anio, mes=mes).select_related("contrato__inquilino", "contrato__propiedad")
    ).order_by("fecha_vencimiento", "contrato__inquilino__nombre")
    filas = _filas_cuotas(qs, hoy, tasa_mora())

    conteo = {estado: 0 for estado in ("pendiente", "parcial", "pagada", "vencida")}
    for fila in filas:
        conteo[fila["estado"]] += 1
    estado = request.GET.get("estado", "")
    visibles = [f for f in filas if f["estado"] == estado] if estado in conteo else filas

    a_pagar = None
    pagar = request.GET.get("pagar")
    if pagar:
        a_pagar = next((f for f in filas if str(f["cuota"].pk) == pagar), None)
    form = PagoEfectivoForm(initial={
        # Se sugiere el saldo de la cuota. La mora es informativa: el sistema no la imputa como cuota (RN-04).
        "importe": a_pagar["saldo"] if a_pagar else None,
        "fecha": hoy,
    })

    previo = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    siguiente = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    return render(request, "panel/cuotas.html", {
        "seccion": "cuotas",
        "anio": anio,
        "mes": mes,
        "filas": visibles,
        "total": len(filas),
        "conteo": conteo,
        "estado": estado if estado in conteo else "",
        "a_pagar": a_pagar,
        "form": form,
        "url_previo": _url_cuotas(*previo),
        "url_siguiente": _url_cuotas(*siguiente),
        "es_mes_actual": (anio, mes) == (hoy.year, hoy.month),
    })


@require_POST
@personal_requerido
def cuotas_generar(request):
    form = PeriodoForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Período inválido.")
        return redirect("panel:cuotas")
    anio, mes = form.cleaned_data["anio"], form.cleaned_data["mes"]
    creadas = generar_cuotas_periodo(anio, mes)
    actualizar_estados(timezone.localdate())
    if creadas:
        messages.success(request, f"Se generaron {creadas} cuota(s) para {mes:02d}/{anio}.")
    else:
        messages.warning(request, f"No había cuotas nuevas para {mes:02d}/{anio}: ya estaban generadas o no hay contratos vigentes.")
    return redirect(_url_cuotas(anio, mes))


@require_POST
@personal_requerido
def pago_efectivo(request, cuota_pk):
    cuota = get_object_or_404(Cuota.objects.select_related("contrato__inquilino", "contrato__propiedad"), pk=cuota_pk)
    form = PagoEfectivoForm(request.POST)
    destino = _url_cuotas(cuota.anio, cuota.mes)
    if not form.is_valid():
        errores = "; ".join(e for lista in form.errors.values() for e in lista)
        messages.error(request, f"No se registró el pago: {errores}")
        return redirect(_url_cuotas(cuota.anio, cuota.mes, pagar=cuota.pk))
    try:
        pago = registrar_pago_efectivo(cuota.contrato, form.cleaned_data["importe"], form.cleaned_data["fecha"])
    except PagoInvalido as error:
        messages.error(request, str(error))
        return redirect(destino)
    actualizar_estados(timezone.localdate())
    texto = f"Pago en efectivo registrado: {cuota.contrato.inquilino} · S/ {pago.importe:,.2f} el {pago.fecha:%d/%m/%Y}."
    if pago.excedente:
        texto += f" Quedó un saldo a favor de S/ {pago.excedente:,.2f}."
    messages.success(request, texto)
    return redirect(destino)


# ---------------------------------------------------------------- 6. Inquilinos

@personal_requerido
def inquilinos(request):
    hoy = timezone.localdate()
    tasa = tasa_mora()
    buscar = request.GET.get("q", "").strip()
    lista = Inquilino.objects.prefetch_related("contratos__propiedad").order_by("-activo", "nombre")
    if buscar:
        lista = lista.filter(Q(nombre__icontains=buscar) | Q(documento__icontains=buscar))
    filas = []
    for inquilino in lista:
        contratos_inq = list(inquilino.contratos.all())
        filas.append({
            "inquilino": inquilino,
            "contrato": _contrato_vigente(contratos_inq, hoy),
            "deuda": desglose_deuda(contratos_inq, hoy, tasa)["total"] if contratos_inq else Decimal("0"),
        })
    return render(request, "panel/inquilinos.html", {"seccion": "inquilinos", "filas": filas, "q": buscar})


@personal_requerido
def inquilino(request, pk):
    inquilino = get_object_or_404(Inquilino, pk=pk)
    hoy = timezone.localdate()
    contratos_inq = list(inquilino.contratos.select_related("propiedad").order_by("-fecha_inicio"))
    vigente = _contrato_vigente(contratos_inq, hoy)
    deuda = desglose_deuda(contratos_inq, hoy, tasa_mora())

    abierta = None
    for cuota in con_pagado(Cuota.objects.filter(contrato__in=contratos_inq)).order_by("anio", "mes"):
        if cuota.importe > cuota.pagado:
            abierta = cuota
            break

    reclamos = []
    for reclamo in Reclamo.objects.filter(contrato__in=contratos_inq).select_related("propiedad").prefetch_related("historial"):
        indice = ORDEN_ESTADOS.index(reclamo.estado)
        reclamos.append({
            "reclamo": reclamo,
            "siguiente": ORDEN_ESTADOS[indice + 1] if indice + 1 < len(ORDEN_ESTADOS) else None,
            "ultimo_cambio": list(reclamo.historial.all())[-1] if reclamo.historial.all() else None,
        })

    pagos = Pago.objects.filter(contrato__in=contratos_inq).order_by("-fecha", "-pk")[:8]
    return render(request, "panel/inquilino.html", {
        "seccion": "inquilinos",
        "inquilino": inquilino,
        "contrato": vigente or (contratos_inq[0] if contratos_inq else None),
        "deuda": deuda,
        "cuota_abierta": abierta,
        "reclamos": reclamos,
        "pagos": pagos,
        "hoy": hoy,
    })


@require_POST
@personal_requerido
def reclamo_avanzar(request, pk):
    reclamo = get_object_or_404(Reclamo, pk=pk)
    nuevo = request.POST.get("estado", "")
    try:
        cambiar_estado(reclamo, nuevo, request.user)
        messages.success(request, f"Reclamo REC-{reclamo.pk:03d} pasó a «{reclamo.get_estado_display()}».")
    except ReclamoInvalido as error:
        messages.error(request, str(error))
    return _volver(request, reverse("panel:inquilino", args=[reclamo.contrato.inquilino_id]))


# ---------------------------------------------------------------- 9. Liquidación mensual del propietario

@personal_requerido
def liquidaciones(request):
    hoy = timezone.localdate()
    propietarios = Propietario.objects.order_by("nombre")
    propietario = None
    pid = request.GET.get("propietario")
    if pid:
        propietario = propietarios.filter(pk=pid).first()
    if propietario is None:
        propietario = propietarios.first()
    anio, mes = _periodo(request, hoy)

    liquidacion = detalle = None
    historial = []
    if propietario:
        liquidacion = Liquidacion.objects.filter(propietario=propietario, anio=anio, mes=mes).first()
        if liquidacion:
            detalle = detalle_liquidacion(liquidacion)
        historial = Liquidacion.objects.filter(propietario=propietario).exclude(anio=anio, mes=mes).order_by("-anio", "-mes")[:6]

    return render(request, "panel/liquidaciones.html", {
        "seccion": "liquidaciones",
        "propietarios": propietarios,
        "propietario": propietario,
        "anio": anio,
        "mes": mes,
        "meses": range(1, 13),
        "liquidacion": liquidacion,
        "detalle": detalle,
        "historial": historial,
    })


def _url_liquidacion(propietario_id, anio, mes) -> str:
    return f"{reverse('panel:liquidaciones')}?propietario={propietario_id}&anio={anio}&mes={mes}"


@require_POST
@personal_requerido
def liquidacion_generar(request):
    propietario = get_object_or_404(Propietario, pk=request.POST.get("propietario"))
    form = PeriodoForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Período inválido.")
        return redirect("panel:liquidaciones")
    anio, mes = form.cleaned_data["anio"], form.cleaned_data["mes"]
    try:
        generar_liquidacion(propietario, anio, mes)
        messages.success(request, f"Borrador de {mes:02d}/{anio} calculado con los cobros confirmados y los gastos del mes.")
    except LiquidacionInmutable as error:
        messages.error(request, str(error))
    return redirect(_url_liquidacion(propietario.pk, anio, mes))


@require_POST
@personal_requerido
def liquidacion_estado(request, pk, accion):
    liquidacion = get_object_or_404(Liquidacion, pk=pk)
    servicios = {"aprobar": (aprobar_liquidacion, "aprobada"), "publicar": (publicar_liquidacion, "publicada")}
    if accion not in servicios:
        raise Http404
    servicio, texto = servicios[accion]
    try:
        servicio(liquidacion)
        messages.success(request, f"Liquidación {liquidacion.mes:02d}/{liquidacion.anio} {texto}.")
    except LiquidacionInvalida as error:
        messages.error(request, str(error))
    return redirect(_url_liquidacion(liquidacion.propietario_id, liquidacion.anio, liquidacion.mes))


@personal_requerido
def liquidacion_pdf(request, pk):
    liquidacion = get_object_or_404(Liquidacion.objects.select_related("propietario"), pk=pk)
    try:
        contenido = generar_pdf_liquidacion(liquidacion)
    except LiquidacionInvalida as error:
        messages.error(request, str(error))
        return redirect(_url_liquidacion(liquidacion.propietario_id, liquidacion.anio, liquidacion.mes))
    respuesta = HttpResponse(contenido, content_type="application/pdf")
    nombre = f"liquidacion-{liquidacion.anio}-{liquidacion.mes:02d}-{liquidacion.propietario_id}.pdf"
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta
