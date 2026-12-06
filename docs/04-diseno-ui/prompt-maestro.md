# Prompt maestro de prototipado

Pegar este texto completo en Stitch (o en otra herramienta de diseño). Después, generar pantalla por pantalla, en el orden de la lista.

```text
Diseña un prototipo navegable en español para un sistema de gestión de alquileres de inmobiliarias en Perú. Moneda PEN con formato 1.000,00. Fechas en formato dd/mm/aaaa. Datos de ejemplo: inquilino "M. Rivas", propiedad "Depto 2B", cuota de S/ 1.000,00.

Usuarios:
- Administrador: panel completo, indicadores y liquidaciones.
- Operador: propiedades, contratos, pagos y reclamos.
- Inquilino: portal con su deuda, sus cuotas, pagos por transferencia y reclamos.

Pantallas a diseñar, una por una, con sus estados vacío, cargando y error:
1. Inicio de sesión: correo, contraseña, enlace para recuperar acceso y casilla anti-bots.
2. Panel del administrador: indicadores de cobrado del mes, saldo en mora y ocupación; tabla de cuotas vencidas con filtros; cola de comprobantes con botones Confirmar y Rechazar.
3. Listado de propiedades y ficha de propiedad.
4. Ficha de contrato: inquilino, plazo, cuota inicial, porcentaje de ajuste, próxima vigencia e historial de ajustes en solo lectura.
5. Cuotas del mes: estado (pendiente, parcial, pagada, vencida), saldo, mora y botón Registrar pago en efectivo.
6. Ficha de inquilino: deuda total con capital, mora y saldo a favor; reclamos de mantenimiento con su estado.
7. Portal del inquilino: su deuda, próximas cuotas y botón Pagar por transferencia.
8. Pago por transferencia: importe exacto, datos bancarios con botón Copiar, carga de comprobante (PDF o imagen de hasta 5 MB), número de operación, fecha e importe, y aviso de que el pago queda pendiente de validación.
9. Liquidación mensual del propietario, en borrador y aprobada, con botón Aprobar.

Sistema visual:
- Fondo claro y neutro, tipografía Inter, un solo color de acción sobrio.
- Los estados se distinguen con texto además de color.
- Contraste WCAG AA y diseño responsive desde 360 px.
- Sin animaciones decorativas.
- No hay pago con tarjeta: el pago en línea es solo por transferencia.

Microcopia en español neutro: "Registrar pago", "Subir comprobante", "Pendiente de validación", "Aprobar liquidación".

Entrega: prototipo clicable entre pantallas, con estos flujos completos: cobrar en efectivo, validar un comprobante y pagar por transferencia.
```

## Registro

| Pantalla | ID en Stitch | Verificada visualmente |
|---|---|---|
| 1. Inicio de sesión | | No |
| 2. Panel del administrador | | No |
| 3. Propiedades y ficha | | No |
| 4. Ficha de contrato | | No |
| 5. Cuotas del mes | | No |
| 6. Ficha de inquilino | | No |
| 7. Portal del inquilino | | No |
| 8. Pago por transferencia | | No |
| 9. Liquidación del propietario | | No |
