# 8. Arquitectura de alto nivel

**Estilo elegido:** monolito modular sobre Django, con interfaz renderizada en servidor (Django Templates + HTMX). Es el Stack 1 de referencia del proyecto tipo ([ADR-001](adr/ADR-001-stack-base.md)). Cloudflare cubre todo lo que su plan gratuito permite; la aplicación Django corre en Render porque Cloudflare no ofrece hoy un hosting Django gratuito y estable ([ADR-006](adr/ADR-006-servicios-gratuitos.md)). Estado: **propuesta, pendiente de aprobación**.

## 8.1 Diagrama de contexto y contenedores

```mermaid
flowchart TB
    subgraph Usuarios
        ADM[Administrador y operador]
        INQ[Inquilino]
        PRO[Propietario - fase 2]
    end

    subgraph Cloudflare["Cloudflare - plan gratuito"]
        EDGE[DNS, proxy TLS, CDN, WAF]
        TS[Turnstile - anti-bots]
        CRON[Cron Trigger - Worker]
        R2[(R2 - archivos privados)]
    end

    subgraph Render["Render - web service gratuito"]
        WEB[Aplicación Django + HTMX]
    end

    subgraph Neon["Neon - PostgreSQL gratuito"]
        DB[(Base de datos)]
    end

    MAIL[Resend - correo, plan gratuito]
    BANCO[Cuenta bancaria de la inmobiliaria]

    ADM --> EDGE
    INQ --> EDGE
    PRO -.-> EDGE
    EDGE --> TS
    EDGE --> WEB
    CRON -->|POST con token cada día| WEB
    WEB --> DB
    WEB --> R2
    WEB --> MAIL
    INQ -.->|transferencia fuera del sistema| BANCO
```

## 8.2 Componentes principales

| Componente | Servicio | Plan gratuito | Responsabilidad |
|---|---|---|---|
| DNS, TLS, proxy, CDN y WAF | Cloudflare | Gratuito | Dominio, certificados, caché de estáticos, reglas de límite de tasa |
| Anti-bots | Cloudflare Turnstile | Gratuito | Protege login, registro de reclamos y reporte de pagos |
| Tareas programadas | Cloudflare Cron Trigger (Worker) | Gratuito; 5 disparadores por cuenta | Llama cada día al endpoint `tareas` (cuotas, mora, recordatorios) |
| Archivos privados | Cloudflare R2 | 10 GB-mes | Contratos, DNI, comprobantes, fotos de reclamos |
| Aplicación web | Django + HTMX + Tailwind en Render | Gratuito, con suspensión tras 15 min | Panel administrativo y portal del inquilino (propietario en fase 2) |
| Núcleo de negocio | Django (apps internas) | — | Cuotas, ajustes, mora y liquidaciones |
| Base de datos | PostgreSQL en Neon | 1 GB por proyecto | Datos transaccionales y auditoría |
| Pagos | Transferencia con comprobante, validada por operador | Sin costo | Registro de pagos ([ADR-005](adr/ADR-005-pagos-por-transferencia.md)) |
| Correo | Resend | 3.000 al mes, 100 por día | Notificaciones transaccionales |
| PDF | reportlab (BSD, ver ADR-007) | — | Recibos y liquidaciones |
| Código y CI | GitHub | Gratuito | Repositorio y pruebas automáticas |

## 8.3 Atributos de calidad que guían la arquitectura

| Atributo | Decisión que lo soporta | Requisito |
|---|---|---|
| Consistencia de cálculos | Cálculos en servicios de dominio sin lógica en plantillas | RF-07, RF-17, RNF-22 |
| Seguridad por rol | Autorización en el servidor, filtrada por propiedad y contrato | RNF-08, RN-08 |
| Protección de borde | WAF, límite de tasa y Turnstile delante de la aplicación | RNF-36 |
| Costo cero | Cloudflare primero; resto solo con plan gratuito | ADR-005, ADR-006 |
| Escalado | Aplicación sin estado; caché y archivos fuera del proceso | RNF-15, RNF-16 |
| Trazabilidad | Auditoría en la misma transacción que el cambio | RNF-14, RF-30 |
