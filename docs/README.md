# Sistema de Gestión de Alquileres — Documentación SDD

Documentación del proyecto bajo **Spec-Driven Development (SDD)**: primero se especifica qué debe hacer el sistema y por qué, después se diseña, luego se implementa y se verifica contra la especificación.

## Flujo SDD que seguimos

```mermaid
flowchart LR
    A[Problema y requisitos] --> B[Análisis y diseño]
    B --> C[Arquitectura]
    C --> D[Spec por funcionalidad]
    D --> E[Plan técnico y tareas]
    E --> F[Implementación]
    F --> G[Pruebas unitarias, integración, E2E, carga]
    G -->|discrepancia| D
    G --> H[Despliegue CI/CD]
```

Regla de trabajo: **ningún código se escribe sin una spec aprobada** en `docs/specs/<funcionalidad>/`. Si el código cambia una regla, primero se cambia la spec.

## Mapa de documentos

| Carpeta | Contenido | Entregables cubiertos |
|---|---|---|
| [01-problema-y-requisitos](01-problema-y-requisitos/) | Problema, actores, requisitos funcionales y no funcionales | 1 |
| [02-analisis-y-diseno](02-analisis-y-diseno/) | Casos de uso, modelo de dominio, reglas de negocio | 2 |
| [03-arquitectura](03-arquitectura/) | Arquitectura de alto y bajo nivel, decisiones (ADR) | 3 |
| [specs](specs/) | Una carpeta por funcionalidad (spec → plan → tareas) | 4 |
| [entregables.md](entregables.md) | Índice de los 16 entregables y su estado | Todos |

## Convenciones

- Identificadores estables: `RF-xx` (funcional), `RNF-xx` (no funcional), `RN-xx` (regla de negocio), `UC-xx` (caso de uso), `ADR-xxx` (decisión de arquitectura).
- Estados: `Propuesto` → `Aprobado` → `Implementado` → `Verificado`.
- Todo cambio en la documentación va con su motivo en el mensaje de commit.
