# ADR-006: Servicios en plan gratuito, con Cloudflare como primera opción

- **Estado:** Aprobada
- **Fecha:** 2026-12-06

## Contexto

El proyecto no debe generar costos mensuales. Cloudflare ofrece en plan gratuito DNS, CDN, WAF básico, Turnstile, Cron Triggers y almacenamiento R2, así que se usa primero para todo lo que cubre. Los límites de los planes cambian con frecuencia. Esta tabla se verificó en fuentes públicas el 2026-12-06 y debe revisarse antes de cada despliegue.

## Decisión

| Función | Servicio elegido | Plan gratuito | Límite relevante para el diseño |
|---|---|---|---|
| DNS, TLS, proxy, CDN | Cloudflare | Gratuito | Requiere un dominio propio, que tiene costo de registro anual |
| WAF y límite de tasa | Cloudflare | Reglas básicas | El plan gratuito solo permite períodos de conteo cortos; verificar el detalle |
| Anti-bots | Cloudflare Turnstile | Gratuito | Las fuentes no coinciden en el número de widgets y de verificaciones; verificar |
| Tareas programadas | Cloudflare Cron Triggers | Gratuito | 5 disparadores por cuenta; 10 ms de CPU por invocación; 50 subrequests por solicitud; horario UTC |
| Archivos privados | Cloudflare R2 | Gratuito | 10 GB-mes; 1 millón de operaciones clase A y 10 millones de clase B al mes; egreso gratuito |
| Caché de borde | Cloudflare CDN | Gratuito | Solo contenido sin datos personales |
| Aplicación web | Render (web service) | Gratuito | Suspende tras 15 min sin tráfico; arranque de ~1 min; no incluye cron |
| Base de datos | Neon (PostgreSQL) | Gratuito | 1 GB por proyecto (20 GB total); 100 CU-hora por proyecto y mes; sin cargos por excedente |
| Correo | Resend | Gratuito | 3.000 correos al mes y 100 por día. Se revisa si Cloudflare ofrece envío transaccional gratuito antes de cambiar |
| Código y CI | GitHub | Gratuito | Acciones de CI dentro de la cuota gratuita |
| Pruebas de carga | k6 (open source) | Gratuito | Se ejecuta en la máquina del equipo |
| Caché de aplicación | Caché de Django sobre la base de datos | Gratuito | Sin Redis |
| Cobros | Transferencia con comprobante | Sin costo | ADR-005 |
| PDF | reportlab (ver [ADR-007](ADR-007-pdf-reportlab.md)) | Gratuito (BSD) | — |

**Costo mensual proyectado: USD 0**, siempre que se respeten los límites de arriba. El único costo no mensual es el registro del dominio.

## Excepción: Django no corre en Cloudflare

Cloudflare permite ejecutar Python en Workers, pero está en beta. Para usar Django sobre Cloudflare, el camino actual es un adaptador comunitario (`django-cf`) con base D1, y ese adaptador deshabilita las transacciones. Nuestro diseño de pagos y de cuotas depende de transacciones atómicas y de restricciones de exclusión de Postgres ([ADR-002](ADR-002-base-de-datos.md)). Por eso Django queda en Render. **Aprobada por el responsable del proyecto el 2026-12-06.** Se revisa esta decisión cuando Python Workers salga de beta, o cuando D1 o Hyperdrive ofrezcan transacciones suficientes.

## Consecuencias

- El límite de 100 correos por día obliga a priorizar vencimientos (RN-11, RNF-33).
- El tope de 1 GB en Neon obliga a monitoreo (RNF-34).
- La primera carga tras inactividad puede tardar hasta un minuto (RNF-32).
- No hay garantía de disponibilidad en el plan gratuito (RNF-04).
- Sin dominio propio, la entrada es un Worker de Cloudflare en `workers.dev`: sirve los estáticos, pasa el resto a Render y ejecuta el cron ([guía](../../despliegue.md)).
- Mientras no haya R2, los documentos privados se guardan en PostgreSQL, porque el disco de Render gratuito no es permanente.

## Fuentes consultadas (2026-12-06)

- Cloudflare Workers, límites: [developers.cloudflare.com/workers/platform/limits](https://developers.cloudflare.com/workers/platform/limits)
- Cloudflare Cron Triggers: [developers.cloudflare.com/workers/configuration/cron-triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/)
- Cloudflare Turnstile, planes: [developers.cloudflare.com/turnstile/plans](https://developers.cloudflare.com/turnstile/plans)
- Cloudflare Python Workers y Django: [developers.cloudflare.com/workers/languages/python/packages/django](https://developers.cloudflare.com/workers/languages/python/packages/django/)
- Cloudflare R2, precios: [developers.cloudflare.com/r2/pricing](https://developers.cloudflare.com/r2/pricing/)
- Render, plan gratuito: [render.com/docs/free](https://render.com/docs/free)
- Neon, límites del plan gratuito: [neon.com/faqs/free-plan-limits-and-quotas](https://neon.com/faqs/free-plan-limits-and-quotas)
- Resend, precios: [resend.com/pricing](https://resend.com/pricing)
- Mercado Pago Perú (tarifa de tarjetas, fuente no oficial): [kom.pe](https://kom.pe/como-integrar-mercado-pago-woocommerce-peru/)
