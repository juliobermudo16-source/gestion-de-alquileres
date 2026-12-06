# ADR-005: Pagos por transferencia bancaria con comprobante, validados por el operador

- **Estado:** Propuesta
- **Fecha:** 2026-12-06
- **Reemplaza:** [ADR-004](ADR-004-cobros-mercado-pago.md)

## Contexto

El inquilino necesita pagar y el sistema necesita registrar el pago sin costo por transacción. Ninguna pasarela de cobro en línea es gratuita por transacción.

## Decisión

- El sistema **no procesa cobros**. Muestra al inquilino los datos bancarios de la inmobiliaria y el importe exacto de las cuotas elegidas.
- El inquilino transfiere desde su banco y **sube el comprobante** con número de operación, fecha e importe (RF-12).
- El pago nace en estado `reportado`. Solo al **confirmarlo el operador** (RF-13) afecta cuotas y saldos (RN-12).
- Un par `(medio, numero_operacion)` no puede confirmarse dos veces (RN-09).
- Los pagos en efectivo los registra directamente el operador (RF-10).

## Alternativas consideradas

- **Mercado Pago u otra pasarela:** descartadas por comisión (ADR-004).
- **Pago en efectivo solamente:** insuficiente; el cliente pidió poder pagar desde el portal.

## Consecuencias

- Sin conciliación bancaria automática (ya fuera de alcance, sección 1.5). La validación es manual.
- Mayor carga operativa para el operador. Se mitiga con la cola de comprobantes pendientes en el panel.
- Si más adelante se acepta una comisión, se crea un ADR nuevo para la pasarela.
