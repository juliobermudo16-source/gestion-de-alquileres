# Spec: Tarea diaria y endpoint protegido

- **Estado:** Aprobado (2026-12-06, por continuar la implementación)
- **Requisitos:** RF-07, RF-09, RF-14, RNF-27
- **Reglas:** RN-02, RN-04
- **Decisiones:** ADR-003 (Cloudflare Cron Trigger llama a un endpoint protegido)

## Comportamiento

- Una vez por día, un Cron Trigger de Cloudflare hace `POST /api/tareas/diarias/` con el header `Authorization: Bearer <token>`.
- Sin token válido o con el token mal escrito, responde **401** y no hace nada. Si el token no está configurado en el servidor, el endpoint también responde 401.
- Solo acepta `POST`. Cualquier otro método responde **405**.
- La tarea:
  1. Genera las cuotas del mes de la fecha de proceso (RF-07).
  2. Recalcula el estado de cada cuota, y marca **vencida** las cuotas con saldo después de su vencimiento (RF-09, RF-14).
- **Una sola ejecución por fecha:** si la tarea ya corrió ese día, responde 200 con `ya_ejecutada: true` y no vuelve a trabajar.
- Responde JSON con el resultado: cuotas creadas y estados actualizados.

## Criterios de aceptación

- [x] **CA-T01** Una cuota vencida el 10/01 sin pagos pasa a `vencida` al procesar el 11/01, y sigue `pendiente` el 10/01.
- [x] **CA-T02** La tarea del 01/03 crea la cuota de marzo de cada contrato vigente.
- [x] **CA-T03** Ejecutar la tarea dos veces el mismo día no repite el trabajo.
- [x] **CA-T04** Un POST sin token o con token incorrecto responde 401.
- [x] **CA-T05** Un GET responde 405 aun con token correcto.
- [x] **CA-T06** Con token correcto, responde 200 con JSON.

## Fuera de alcance

- Recordatorios por correo (spec aparte).
- Reintentos del Worker (se configuran en Cloudflare, no en Django).
