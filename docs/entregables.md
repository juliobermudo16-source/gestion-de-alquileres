# Índice de entregables

Estado al 2026-12-06. Leyenda: **Borrador** = redactado y pendiente de revisión · **Preliminar** = contenido parcial dentro de otro documento · **Pendiente** = no iniciado.

| # | Entregable | Dónde está | Estado |
|---|---|---|---|
| 1 | Identificación del problema y requerimientos | [01-problema-y-requisitos](01-problema-y-requisitos/) | Borrador |
| 2 | Análisis y diseño del sistema | [02-analisis-y-diseno](02-analisis-y-diseno/) | Borrador |
| 3 | Arquitectura de bajo y alto nivel | [03-arquitectura](03-arquitectura/) y [ADR](03-arquitectura/adr/) | Borrador (ADR en propuesta) |
| 4 | Desarrollo basado en SDD | [specs](specs/) | Avance local: 9 funcionalidades con spec, tareas y pruebas (cobranza, pagos, tarea diaria, contratos, liquidaciones, PDF, reclamos, portal, comprobantes) |
| 5 | Pruebas unitarias e integración | Criterios en RF y RNF-22 | Avance local: 102 pruebas del backend en verde. Falta medir cobertura (RNF-22: ≥ 80 % en cálculo) |
| 6 | Pruebas End to End | Criterios en casos de uso (UC) | Pendiente (la interfaz ya está; falta automatizar los recorridos en navegador) |
| 7 | Interfaz y experiencia de usuario | [Prompts y estado en Stitch](04-diseno-ui/pantallas.md), RNF-18 a RNF-21 | Avance: las nueve pantallas de Stitch implementadas (panel en `/panel/`, portal en `/portal/`) y revisadas en navegador con `cargar_demo`; falta la revisión de accesibilidad (RNF-18 a RNF-21) |
| 8 | Escalabilidad del frontend y backend | [9.7 Escalado](03-arquitectura/02-arquitectura-bajo-nivel.md) y RNF-15, RNF-16 | Preliminar |
| 9 | Escalabilidad de base de datos | [9.3 Modelo físico](03-arquitectura/02-arquitectura-bajo-nivel.md) y RNF-17 | Preliminar |
| 10 | Dominio o subdominio, DNS y CDN | Cloudflare (DNS, proxy, TLS, WAF), [ADR-006](03-arquitectura/adr/ADR-006-servicios-gratuitos.md) | Preparado con subdominio `workers.dev` ([guía](despliegue.md)); falta publicarlo |
| 11 | Implementación de caché | [9.6 Caché](03-arquitectura/02-arquitectura-bajo-nivel.md): Cloudflare CDN y caché de Django | Preliminar |
| 12 | CI/CD | GitHub (pruebas), Render (despliegue) y Cloudflare Cron Triggers (tareas); RNF-28 | Despliegue preparado ([guía](despliegue.md)): Render se actualiza con cada push; falta publicarlo y automatizar las pruebas en GitHub |
| 13 | Pruebas de carga con k6 | RNF-01 a RNF-03 | Pendiente (requiere despliegue) |
| 14 | Código fuente y base de datos en GitHub | Repositorio aún no inicializado (ver guía local en [backend/README.md](../backend/README.md)) | Pendiente |
| 15 | Informe final | Pendiente (se arma al final con los anteriores) | Pendiente |
| 16 | Presentación y dominio del tema | Pendiente | Pendiente |

**Costo proyectado: USD 0** con servicios de plan gratuito (ver [ADR-006](03-arquitectura/adr/ADR-006-servicios-gratuitos.md)). El único costo no mensual es el registro de un dominio propio.

## Preguntas abiertas

Ver [PA-01 a PA-07](01-problema-y-requisitos/01-problema.md#17-preguntas-abiertas). **PA-01 a PA-07 respondidas** el 2026-12-06. Queda por confirmar el detalle de RN-04 (interés por mes completo o proporcional a los días).
