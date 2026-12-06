from django.conf import settings
from django.db import models


class ReclamoInmutable(Exception):
    """Un registro del historial de reclamos no se modifica ni se borra (RF-25, CA-R06)."""


ESTADOS_RECLAMO = [
    ("nuevo", "Nuevo"),
    ("en_curso", "En curso"),
    ("resuelto", "Resuelto"),
    ("cerrado", "Cerrado"),
]


class Reclamo(models.Model):
    propiedad = models.ForeignKey("contratos.Propiedad", on_delete=models.PROTECT, related_name="reclamos")
    contrato = models.ForeignKey("contratos.Contrato", on_delete=models.PROTECT, related_name="reclamos")
    descripcion = models.TextField()
    fecha = models.DateField()
    estado = models.CharField(max_length=20, choices=ESTADOS_RECLAMO, default="nuevo")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]

    def __str__(self):
        return f"Reclamo {self.pk} · {self.get_estado_display()}"


class HistorialReclamo(models.Model):
    reclamo = models.ForeignKey(Reclamo, on_delete=models.PROTECT, related_name="historial")
    estado_anterior = models.CharField(max_length=20, choices=ESTADOS_RECLAMO, null=True, blank=True)
    estado_nuevo = models.CharField(max_length=20, choices=ESTADOS_RECLAMO)
    responsable = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha", "pk"]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise ReclamoInmutable("El historial no se modifica.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ReclamoInmutable("El historial no se borra.")
