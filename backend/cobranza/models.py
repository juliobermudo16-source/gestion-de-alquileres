from django.db import models


class Cuota(models.Model):
    contrato = models.ForeignKey("contratos.Contrato", on_delete=models.PROTECT, related_name="cuotas")
    anio = models.PositiveSmallIntegerField()
    mes = models.PositiveSmallIntegerField()
    importe = models.DecimalField(max_digits=14, decimal_places=2)
    fecha_vencimiento = models.DateField()
    estado = models.CharField(
        max_length=20,
        choices=[("pendiente", "Pendiente"), ("parcial", "Parcial"), ("pagada", "Pagada"), ("vencida", "Vencida")],
        default="pendiente",
    )

    class Meta:
        ordering = ["anio", "mes"]
        constraints = [
            models.UniqueConstraint(fields=["contrato", "anio", "mes"], name="cuota_unica_por_periodo"),
        ]

    def __str__(self):
        return f"{self.contrato} · {self.mes:02d}/{self.anio}"


class Pago(models.Model):
    MEDIOS = [("efectivo", "Efectivo"), ("transferencia", "Transferencia")]
    ESTADOS = [
        ("reportado", "Reportado"),
        ("confirmado", "Confirmado"),
        ("rechazado", "Rechazado"),
        ("anulado", "Anulado"),
    ]

    contrato = models.ForeignKey("contratos.Contrato", on_delete=models.PROTECT, related_name="pagos")
    medio = models.CharField(max_length=20, choices=MEDIOS)
    numero_operacion = models.CharField(max_length=60, null=True, blank=True)
    importe = models.DecimalField(max_digits=14, decimal_places=2)
    fecha = models.DateField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default="reportado")
    excedente = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["medio", "numero_operacion"],
                condition=models.Q(numero_operacion__isnull=False),
                name="pago_operacion_unica",
            ),
        ]


class PagoCuota(models.Model):
    pago = models.ForeignKey(Pago, on_delete=models.CASCADE, related_name="aplicaciones")
    cuota = models.ForeignKey(Cuota, on_delete=models.PROTECT, related_name="aplicaciones")
    importe = models.DecimalField(max_digits=14, decimal_places=2)


class EjecucionTarea(models.Model):
    """Registro de cada corrida de una tarea periódica (ADR-003). Evita dobles ejecuciones."""

    nombre = models.CharField(max_length=60)
    fecha = models.DateField()
    ejecutada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["nombre", "fecha"], name="ejecucion_unica_por_dia"),
        ]
