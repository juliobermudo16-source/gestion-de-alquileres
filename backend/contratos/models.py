from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q


class AjusteInmutable(Exception):
    """Un ajuste registrado no puede editarse ni borrarse (RF-30, CA-11)."""


class Propietario(models.Model):
    nombre = models.CharField(max_length=120)
    documento = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    telefono = models.CharField(max_length=30, blank=True)

    def __str__(self):
        return self.nombre


class Propiedad(models.Model):
    nombre = models.CharField(max_length=60, blank=True, help_text="Unidad, por ejemplo «Depto 2B». Opcional.")
    direccion = models.CharField(max_length=200)
    distrito = models.CharField(max_length=60, blank=True)
    propietario = models.ForeignKey(Propietario, on_delete=models.PROTECT, related_name="propiedades")
    activa = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "propiedades"

    def __str__(self):
        return self.etiqueta

    @property
    def etiqueta(self) -> str:
        """Nombre corto de la unidad; si no tiene, la dirección."""
        return self.nombre or self.direccion


class Inquilino(models.Model):
    nombre = models.CharField(max_length=120)
    documento = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    telefono = models.CharField(max_length=30, blank=True)
    activo = models.BooleanField(default=True)
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="inquilino"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["documento"],
                condition=Q(activo=True),
                name="inquilino_documento_unico_activo",
            ),
        ]

    def __str__(self):
        return self.nombre


class Contrato(models.Model):
    propiedad = models.ForeignKey(Propiedad, on_delete=models.PROTECT, related_name="contratos")
    inquilino = models.ForeignKey(Inquilino, on_delete=models.PROTECT, related_name="contratos")
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    cuota_inicial = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    porcentaje_ajuste = models.DecimalField(max_digits=5, decimal_places=2)
    porcentaje_honorarios = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    dia_vencimiento = models.PositiveSmallIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(31)]
    )

    def __str__(self):
        return f"{self.propiedad} · {self.inquilino}"

    @property
    def codigo(self) -> str:
        return f"CTR-{self.fecha_inicio.year}-{self.pk:03d}"

    def estado_en(self, fecha) -> str:
        """vigente, por_iniciar o finalizado en la fecha dada."""
        if fecha < self.fecha_inicio:
            return "por_iniciar"
        if fecha > self.fecha_fin:
            return "finalizado"
        return "vigente"


class AjusteContrato(models.Model):
    contrato = models.ForeignKey(Contrato, on_delete=models.PROTECT, related_name="ajustes")
    fecha_vigencia = models.DateField()
    importe_anterior = models.DecimalField(max_digits=14, decimal_places=2)
    importe_nuevo = models.DecimalField(max_digits=14, decimal_places=2)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["fecha_vigencia"]
        constraints = [
            models.UniqueConstraint(fields=["contrato", "fecha_vigencia"], name="ajuste_unico_por_vigencia"),
        ]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise AjusteInmutable("Un ajuste registrado no se puede modificar.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AjusteInmutable("Un ajuste registrado no se puede borrar.")
