from io import BytesIO

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from liquidaciones.models import Liquidacion
from liquidaciones.servicios import LiquidacionInvalida

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre",
]


def soles(importe) -> str:
    return f"S/ {importe:,.2f}"


def generar_pdf_liquidacion(liq: Liquidacion) -> bytes:
    """PDF de una liquidación aprobada o publicada (RF-19). Un borrador todavía puede cambiar."""
    estado = Liquidacion.objects.get(pk=liq.pk).estado
    if estado not in ("aprobada", "publicada"):
        raise LiquidacionInvalida("Solo se genera el PDF de una liquidación aprobada o publicada.")

    estilos = getSampleStyleSheet()
    periodo = f"{MESES[liq.mes - 1]} de {liq.anio}"
    filas = [
        ["Concepto", "Importe"],
        ["Cobrado del período", soles(liq.total_cobrado)],
        ["(-) Gastos imputados", soles(liq.total_gastos)],
        ["(-) Honorarios", soles(liq.honorarios)],
        ["Saldo a liquidar al propietario", soles(liq.neto)],
    ]
    tabla = Table(filas, colWidths=[330, 150])
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5E7EB")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9CA3AF")),
    ]))

    elementos = [
        Paragraph(settings.INMOBILIARIA_NOMBRE, estilos["Heading2"]),
        Paragraph(f"RUC: {settings.INMOBILIARIA_RUC}", estilos["Normal"]),
        Spacer(1, 16),
        Paragraph("Liquidación al propietario", estilos["Heading1"]),
        Paragraph(f"Propietario: {liq.propietario.nombre}", estilos["Normal"]),
        Paragraph(f"Período: {periodo}", estilos["Normal"]),
        Spacer(1, 16),
        tabla,
    ]

    buffer = BytesIO()
    documento = SimpleDocTemplate(buffer, pagesize=A4, title=f"Liquidación {periodo}")
    documento.build(elementos)
    return buffer.getvalue()
