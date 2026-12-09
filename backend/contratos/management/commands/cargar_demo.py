"""Carga datos de demostración para recorrer el panel y el portal.

Uso (en una base sin propiedades):

    python manage.py cargar_demo
    python manage.py cargar_demo --si-vacia   # si ya hay datos, no hace nada (para despliegues)

Crea dos usuarios de prueba:
- ``demo-admin`` (personal): entra a /panel/.
- ``demo-inquilino``: entra a /portal/.

La contraseña de ambos es ``DEMO_PASSWORD`` del entorno. En local, si no está, se usa
``demo-rentaandes``; publicado en internet (``DEBUG`` apagado) es obligatoria, porque la
contraseña por defecto está a la vista en el repositorio.
"""

import os
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from cobranza.servicios import (
    actualizar_estados,
    confirmar_pago,
    generar_cuotas_periodo,
    registrar_pago_efectivo,
    reportar_transferencia,
)
from contratos.models import Inquilino, Propiedad, Propietario
from contratos.servicios import registrar_contrato
from documentos.servicios import guardar_documento
from liquidaciones.models import Gasto
from liquidaciones.servicios import generar_liquidacion
from reclamos.servicios import ORDEN_ESTADOS, cambiar_estado, crear_reclamo

CONTRASENA_POR_DEFECTO = "demo-rentaandes"
LARGO_MINIMO_PUBLICO = 12
PDF_MINIMO = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def mover_meses(fecha: date, meses: int) -> date:
    """Primer día del mes desplazado ``meses`` respecto de ``fecha``."""
    total = fecha.year * 12 + (fecha.month - 1) + meses
    return date(total // 12, total % 12 + 1, 1)


class Command(BaseCommand):
    help = "Carga propiedades, contratos, cuotas, pagos y reclamos de ejemplo."

    def add_arguments(self, parser):
        parser.add_argument("--si-vacia", action="store_true", help="No falla si la base ya tiene datos.")

    def handle(self, *args, **opciones):
        if Propiedad.objects.exists() or User.objects.filter(username__in=["demo-admin", "demo-inquilino"]).exists():
            if opciones["si_vacia"]:
                self.stdout.write("La base ya tiene datos: no se carga la demostración.")
                return
            raise CommandError("La base ya tiene propiedades; usa una base vacía (DJANGO_DB_PATH).")

        contrasena = os.environ.get("DEMO_PASSWORD", "")
        if not settings.DEBUG and len(contrasena) < LARGO_MINIMO_PUBLICO:
            raise CommandError(f"Con DEBUG apagado define DEMO_PASSWORD, de {LARGO_MINIMO_PUBLICO} caracteres o más.")
        contrasena = contrasena or CONTRASENA_POR_DEFECTO
        hoy = date.today()
        with transaction.atomic():
            self._cargar(hoy, contrasena)
        self.stdout.write(self.style.SUCCESS(
            "Datos de demostración cargados. Usuarios: demo-admin (panel) y demo-inquilino (portal)."
        ))

    def _cargar(self, hoy: date, contrasena: str) -> None:
        admin = User.objects.create_user("demo-admin", password=contrasena, is_staff=True, is_superuser=True)
        usuario_inq = User.objects.create_user("demo-inquilino", password=contrasena)

        lucia = Propietario.objects.create(nombre="Lucía Paredes Quispe", documento="10456789012")
        carlos = Propietario.objects.create(nombre="Carlos Huamán Rojas", documento="10987654321")

        props = [
            Propiedad.objects.create(nombre="Depto 2B", direccion="Jr. Lima 245", distrito="Ayacucho", propietario=lucia),
            Propiedad.objects.create(nombre="Depto 4A", direccion="Jr. Lima 245", distrito="Ayacucho", propietario=lucia),
            Propiedad.objects.create(nombre="Casa Los Olivos", direccion="Av. Cusco 1180", distrito="Jesús Nazareno", propietario=carlos),
            Propiedad.objects.create(nombre="Local 1", direccion="Jr. Asamblea 310", distrito="Ayacucho", propietario=carlos),
        ]

        ana = Inquilino.objects.create(
            nombre="Ana Torres", documento="45678912", email="ana@example.com", usuario=usuario_inq
        )
        jorge = Inquilino.objects.create(nombre="Jorge Mendoza", documento="41234567", telefono="966 123 456")
        rosa = Inquilino.objects.create(nombre="Rosa Gutiérrez", documento="47896541")

        inicio = mover_meses(hoy, -8)
        fin = date(inicio.year + 2, inicio.month, 1) - timedelta(days=1)  # dos años exactos
        c_ana = registrar_contrato(props[0], ana, inicio, fin, Decimal("1650.00"), Decimal("5"), 5, Decimal("8"))
        c_jorge = registrar_contrato(props[2], jorge, inicio, fin, Decimal("2200.00"), Decimal("4"), 10, Decimal("10"))
        c_rosa = registrar_contrato(props[3], rosa, mover_meses(hoy, -3), fin, Decimal("3100.00"), Decimal("5"), 1, Decimal("8"))

        for desplazamiento in range(-4, 1):
            periodo = mover_meses(hoy, desplazamiento)
            generar_cuotas_periodo(periodo.year, periodo.month)

        # Ana: al día salvo el mes actual; transferencia del mes pasado pendiente de validar.
        for cuota in c_ana.cuotas.order_by("anio", "mes")[:3]:
            registrar_pago_efectivo(c_ana, cuota.importe, cuota.fecha_vencimiento)
        pasado = c_ana.cuotas.order_by("anio", "mes")[3]
        pago = reportar_transferencia(c_ana, pasado.importe, hoy, "884210")
        guardar_documento(
            "comprobante_pago", ContentFile(PDF_MINIMO, name="comprobante.pdf"), usuario_inq, contrato=c_ana, pago=pago
        )

        # Jorge: debe dos meses, con un pago parcial.
        cuotas_jorge = list(c_jorge.cuotas.order_by("anio", "mes"))
        for cuota in cuotas_jorge[:2]:
            registrar_pago_efectivo(c_jorge, cuota.importe, cuota.fecha_vencimiento)
        registrar_pago_efectivo(c_jorge, Decimal("1000.00"), cuotas_jorge[2].fecha_vencimiento)

        # Rosa: pagó todo por transferencia confirmada.
        for i, cuota in enumerate(c_rosa.cuotas.order_by("anio", "mes")):
            confirmar_pago(reportar_transferencia(c_rosa, cuota.importe, cuota.fecha_vencimiento, f"55{i:04d}"))

        actualizar_estados(hoy)

        crear_reclamo(c_ana, "Filtración en el lavadero de la cocina", hoy, usuario_inq)
        otro = crear_reclamo(c_jorge, "La terma no enciende", mover_meses(hoy, -1), admin)
        _avanzar(otro, admin)

        mes_pasado = mover_meses(hoy, -1)
        Gasto.objects.create(propiedad=props[2], fecha=mes_pasado, concepto="Cambio de terma", importe=Decimal("380.00"))
        generar_liquidacion(lucia, mes_pasado.year, mes_pasado.month)
        generar_liquidacion(carlos, mes_pasado.year, mes_pasado.month)


def _avanzar(reclamo, responsable) -> None:
    """Avanza el reclamo un paso según el orden de estados."""
    siguiente = ORDEN_ESTADOS[ORDEN_ESTADOS.index(reclamo.estado) + 1]
    cambiar_estado(reclamo, siguiente, responsable)
