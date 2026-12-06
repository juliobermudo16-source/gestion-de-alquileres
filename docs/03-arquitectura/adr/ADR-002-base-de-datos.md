# ADR-002: Base de datos — PostgreSQL en Neon (plan gratuito)

- **Estado:** Aprobada (Neon como excepción, 2026-12-06)
- **Fecha:** 2026-12-06

## Contexto

Los cálculos de cuotas, pagos y liquidaciones requieren transacciones, restricciones de unicidad y de no solapamiento de fechas. El proyecto no puede generar costos mensuales ([ADR-006](ADR-006-servicios-gratuitos.md)).

## Decisión

Usar **PostgreSQL** en **Neon, plan gratuito**: 1 GB de almacenamiento por proyecto (hasta 20 GB entre proyectos), 100 CU-hora de cómputo por proyecto y mes, sin cargos por excedente. Al llegar al tope de almacenamiento, las escrituras fallan hasta liberar espacio.

## Alternativas consideradas

- **Supabase (Postgres) gratuito:** ofrece autenticación y archivos, pero pausa proyectos inactivos y su tope de almacenamiento es menor (500 MB según el proyecto tipo).
- **SQLite:** descartado; no soporta la concurrencia ni las restricciones de exclusión que necesitamos.
- **Cloudflare D1 (SQLite):** descartado. El adaptador de Django para D1 es comunitario y deshabilita las transacciones, lo que rompe el registro atómico de pagos (9.4). Además, SQLite no tiene restricciones de exclusión.

## Consecuencias

- Monitoreo del uso de almacenamiento con alerta al 80% (RNF-34).
- Copias lógicas diarias con `pg_dump` (RNF-05), porque el plan gratuito no garantiza copias de seguridad completas.
- Pruebas de integración contra PostgreSQL real, no SQLite.
- Migraciones con el ORM de Django.
