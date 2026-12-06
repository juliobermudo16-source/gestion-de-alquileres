"""Filtros y etiquetas del diseño RentaAndes (Stitch) compartidos por el panel y el portal."""

from decimal import Decimal

from django import template
from django.urls import reverse

register = template.Library()

MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Setiembre", "Octubre", "Noviembre", "Diciembre",
]

# Tonos del sistema de diseño: fondo y texto de cada insignia.
TONOS = {
    "exito": "bg-light-success-container text-light-on-success-container",
    "aviso": "bg-light-warning-container text-light-on-warning-container",
    "error": "bg-light-error-container text-light-on-error-container",
    "info": "bg-light-secondary-container text-light-primary",
    "neutro": "bg-light-surface-container text-light-on-surface-variant",
}

# estado -> (tono, ícono de Material Symbols, texto)
ESTADOS = {
    # Cuotas
    "pendiente": ("aviso", "schedule", "Pendiente"),
    "parcial": ("info", "pie_chart", "Parcial"),
    "pagada": ("exito", "check_circle", "Pagada"),
    "vencida": ("error", "error", "Vencida"),
    # Pagos
    "reportado": ("aviso", "schedule", "Pendiente de validación"),
    "confirmado": ("exito", "check_circle", "Confirmado"),
    "rechazado": ("error", "cancel", "Rechazado"),
    "anulado": ("neutro", "block", "Anulado"),
    # Reclamos
    "nuevo": ("info", "fiber_new", "Nuevo"),
    "en_curso": ("aviso", "build", "En curso"),
    "resuelto": ("exito", "check_circle", "Resuelto"),
    "cerrado": ("neutro", "lock", "Cerrado"),
    # Liquidaciones
    "borrador": ("aviso", "edit_document", "Borrador"),
    "aprobada": ("exito", "check_circle", "Aprobada"),
    "publicada": ("info", "verified", "Publicada"),
    # Contratos y propiedades
    "vigente": ("exito", "verified", "Vigente"),
    "por_iniciar": ("info", "event", "Por iniciar"),
    "finalizado": ("neutro", "history", "Finalizado"),
    "alquilada": ("exito", "check_circle", "Alquilada"),
    "disponible": ("neutro", "key", "Disponible"),
    "inactivo": ("neutro", "person_off", "Inactivo"),
}


@register.filter
def soles(importe) -> str:
    """S/ 1,650.00 (formato peruano). Los negativos llevan el signo delante: - S/ 80.00."""
    if importe is None or importe == "":
        return "—"
    valor = Decimal(importe)
    signo = "- " if valor < 0 else ""
    return f"{signo}S/ {abs(valor):,.2f}"


@register.filter
def nombre_mes(mes) -> str:
    try:
        return MESES[int(mes) - 1]
    except (TypeError, ValueError, IndexError):
        return ""


@register.filter
def porcentaje(valor) -> str:
    if valor is None:
        return "—"
    return f"{Decimal(valor):.2f} %"


@register.simple_tag
def secciones_panel():
    """(clave, nombre, url) de cada sección del menú del panel, en el orden del diseño."""
    return [
        (clave, nombre, reverse(ruta))
        for clave, nombre, ruta in (
            ("panel", "Panel", "panel:inicio"),
            ("propiedades", "Propiedades", "panel:propiedades"),
            ("contratos", "Contratos", "panel:contratos"),
            ("cuotas", "Cuotas", "panel:cuotas"),
            ("inquilinos", "Inquilinos", "panel:inquilinos"),
            ("liquidaciones", "Liquidaciones", "panel:liquidaciones"),
        )
    ]


@register.simple_tag
def secciones_portal():
    return [
        (clave, nombre, reverse(ruta))
        for clave, nombre, ruta in (
            ("inicio", "Mi cuenta", "portal:inicio"),
            ("reportar", "Pagar por transferencia", "portal:reportar"),
            ("pagos", "Mis pagos", "portal:pagos"),
            ("reclamos", "Mis reclamos", "portal:reclamos"),
        )
    ]


@register.inclusion_tag("rentaandes/_insignia.html")
def insignia(estado, texto=None):
    tono, icono, etiqueta = ESTADOS.get(estado, ("neutro", "info", str(estado).replace("_", " ").capitalize()))
    return {"clases": TONOS[tono], "icono": icono, "texto": texto or etiqueta}
