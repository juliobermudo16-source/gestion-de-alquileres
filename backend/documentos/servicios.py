import os

from django.core import signing
from django.urls import reverse

from documentos.models import Documento

TAMANO_MAXIMO = 5 * 1024 * 1024  # 5 MB (RF-12)
SALT_DESCARGA = "documentos.descarga"
VIGENCIA_SEGUNDOS = 5 * 60  # RNF-10

# Extensión aceptada -> firma del contenido (los primeros bytes del archivo).
FIRMAS = {
    "pdf": b"%PDF-",
    "png": b"\x89PNG\r\n\x1a\n",
    "jpg": b"\xff\xd8\xff",
}
EXTENSIONES = {".pdf": "pdf", ".png": "png", ".jpg": "jpg", ".jpeg": "jpg"}


class DocumentoInvalido(Exception):
    """El archivo no es un tipo permitido, o supera el tamaño máximo (RF-06, RF-12)."""


def validar_archivo(archivo) -> None:
    if archivo.size > TAMANO_MAXIMO:
        raise DocumentoInvalido("El archivo supera 5 MB.")
    extension = EXTENSIONES.get(os.path.splitext(archivo.name)[1].lower())
    if extension is None:
        raise DocumentoInvalido("Solo se aceptan PDF, PNG o JPEG.")
    cabecera = archivo.read(8)
    archivo.seek(0)
    if not cabecera.startswith(FIRMAS[extension]):
        raise DocumentoInvalido("El contenido del archivo no coincide con su tipo.")


def guardar_documento(tipo, archivo, subido_por, contrato=None, pago=None) -> Documento:
    validar_archivo(archivo)
    return Documento.objects.create(
        tipo=tipo, archivo=archivo, subido_por=subido_por, contrato=contrato, pago=pago
    )


def url_firmada(documento: Documento) -> str:
    """URL que vence a los 5 minutos. La firma impide alterar el documento pedido."""
    token = signing.TimestampSigner(salt=SALT_DESCARGA).sign(str(documento.pk))
    return reverse("documentos:descargar", args=[token])


def abrir_token(token: str):
    """Devuelve el documento si la firma es válida y no venció; si no, None."""
    try:
        pk = signing.TimestampSigner(salt=SALT_DESCARGA).unsign(token, max_age=VIGENCIA_SEGUNDOS)
    except signing.BadSignature:
        return None
    return Documento.objects.filter(pk=pk).first()
