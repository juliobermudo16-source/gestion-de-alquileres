# Especificaciones por funcionalidad (SDD)

Cada funcionalidad vive en su propia carpeta, con tres documentos que se aprueban en orden:

| Archivo | Pregunta que responde | Quién lo aprueba |
|---|---|---|
| `spec.md` | ¿Qué debe hacer y cómo sabemos que está bien? | Cliente / administrador |
| `plan.md` | ¿Cómo lo construimos dentro de la arquitectura? | Equipo técnico |
| `tasks.md` | ¿Qué pasos concretos, en qué orden, y con qué prueba? | Equipo técnico |

Ejemplo de carpeta: `specs/cobranza-cuotas-mensuales/`.

## Plantilla de `spec.md`

```markdown
# Spec: <nombre de la funcionalidad>

- **Estado:** Propuesto | Aprobado | Implementado | Verificado
- **Requisitos:** RF-xx, RNF-xx
- **Reglas:** RN-xx
- **Casos de uso:** UC-xx

## Problema
Qué situación resuelve, en una o dos frases.

## Comportamiento
Descripción en lenguaje del negocio, con ejemplos concretos.

## Criterios de aceptación
- [ ] Dado <contexto>, cuando <acción>, entonces <resultado>.

## Fuera de alcance
Lo que esta funcionalidad no hace.

## Preguntas abiertas
- PA-xx ...
```

## Plantilla de `tasks.md`

```markdown
| ID | Tarea | Prueba que la verifica | Estado |
|---|---|---|---|
| T-01 | Modelo `Cuota` con restricción única | test_cuota_unica_por_periodo | Pendiente |
```

Regla: cada criterio de aceptación tiene al menos una prueba (entregables 5 y 6), y cada prueba cita el ID de requisito.
