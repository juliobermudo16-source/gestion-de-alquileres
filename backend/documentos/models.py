import os
import uuid

from django.conf import settings
from django.db import models

from documentos.storage import almacen_documentos


def ruta_documento(instance, filename):
    extension = os.path.splitext(filename)[1].lower()
    return f"{instance.tipo}/{uuid.uuid4().hex}{extension}"


class Documento(models.Model):
    TIPOS = [
        ("contrato", "Contrato"),
        ("dni", "DNI"),
        ("comprobante_pago", "Comprobante de pago"),
        ("otro", "Otro"),
    ]

    tipo = models.CharField(max_length=30, choices=TIPOS)
    archivo = models.FileField(storage=almacen_documentos, upload_to=ruta_documento)
    contrato = models.ForeignKey(
        "contratos.Contrato", on_delete=models.PROTECT, null=True, blank=True, related_name="documentos"
    )
    pago = models.ForeignKey(
        "cobranza.Pago", on_delete=models.PROTECT, null=True, blank=True, related_name="documentos"
    )
    subido_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_tipo_display()} #{self.pk}"


class ArchivoGuardado(models.Model):
    """Contenido de un documento cuando se guarda en la base (ver AlmacenEnBase)."""

    nombre = models.CharField(max_length=200, unique=True)
    contenido = models.BinaryField()
    creado = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nombre
