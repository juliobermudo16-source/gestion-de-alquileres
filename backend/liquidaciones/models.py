from django.db import models


class LiquidacionInmutable(Exception):
    """Una liquidación aprobada o publicada no se modifica ni se borra (RN-10, CA-L06)."""


class Gasto(models.Model):
    propiedad = models.ForeignKey("contratos.Propiedad", on_delete=models.PROTECT, related_name="gastos")
    fecha = models.DateField()
    concepto = models.CharField(max_length=200)
    importe = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.concepto} · {self.importe}"


class Liquidacion(models.Model):
    ESTADOS = [("borrador", "Borrador"), ("aprobada", "Aprobada"), ("publicada", "Publicada")]

    propietario = models.ForeignKey("contratos.Propietario", on_delete=models.PROTECT, related_name="liquidaciones")
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    total_cobrado = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_gastos = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    honorarios = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    neto = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="borrador")

    class Meta:
        ordering = ["anio", "mes"]
        constraints = [
            models.UniqueConstraint(fields=["propietario", "anio", "mes"], name="liquidacion_unica_por_periodo"),
        ]

    def _bloqueada_en_bd(self):
        return Liquidacion.objects.filter(pk=self.pk).exclude(estado="borrador").exists()

    def save(self, *args, **kwargs):
        if self.pk is not None and self._bloqueada_en_bd():
            raise LiquidacionInmutable("La liquidación ya fue aprobada y no se modifica.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.pk is not None and self._bloqueada_en_bd():
            raise LiquidacionInmutable("La liquidación ya fue aprobada y no se borra.")
        return super().delete(*args, **kwargs)
