# ADR-003: Tareas programadas con Cloudflare Cron Triggers que llaman a un endpoint protegido

- **Estado:** Propuesta (reemplaza la versión con GitHub Actions)
- **Fecha:** 2026-12-06

## Contexto

Necesitamos generar cuotas, detectar mora y enviar recordatorios una vez por día. El plan gratuito de Render suspende el servicio web tras 15 minutos sin tráfico, así que un proceso interno no es confiable, y el cron de Render es un servicio de pago.

## Decisión

Un **Worker de Cloudflare con Cron Trigger** ejecuta una vez por día una llamada `POST /api/tareas/diarias/` al servicio web. La llamada lleva un token de servicio guardado como secreto del Worker. Cloudflare usa horario UTC: 06:00 en Lima equivale a las 11:00 UTC. El Worker solo hace la llamada HTTP; toda la lógica queda en Django, donde el endpoint es idempotente y registra cada corrida en `ejecucion_tarea` (ver 9.3 y 9.4).

Límites del plan gratuito que afectan el diseño (ver [ADR-006](ADR-006-servicios-gratuitos.md)): 5 Cron Triggers por cuenta, 10 ms de CPU por invocación y 50 subrequests por solicitud. Por eso el Worker no hace trabajo pesado. Las fuentes no coinciden sobre si el límite de 5 es por cuenta o por Worker; se confirma en la documentación oficial antes del despliegue.

## Alternativas consideradas

- **GitHub Actions con `schedule`:** válido y gratuito, queda como respaldo. Descartado como principal porque Cloudflare ya cubre el borde y el Worker es más directo.
- **Cron de Render:** descartado; es un servicio de pago.
- **Proceso interno con APScheduler o similar:** descartado; el plan gratuito suspende el proceso.
- **Tareas dentro de un Python Worker:** descartado por ahora; Python Workers está en beta y su integración con Django usa una base D1 que no soporta transacciones ([ADR-002](ADR-002-base-de-datos.md)).

## Consecuencias

- Hay que traducir la hora local a UTC en la configuración.
- El endpoint debe ser idempotente y rechazar llamadas sin token.
- Si el servicio está suspendido, el Worker reintenta una vez tras un minuto antes de registrar el fallo.
- Los fallos se registran en `ejecucion_tarea` y se alertan (RNF-27).
