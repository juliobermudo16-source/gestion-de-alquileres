# ADR-004: Cobros en línea con Mercado Pago (reemplazada)

- **Estado:** Reemplazada por [ADR-005](ADR-005-pagos-por-transferencia.md)
- **Fecha original:** 2026-12-06

## Motivo del reemplazo

El proyecto debe operar sin costos. Mercado Pago cobra comisión por cada cobro. Según una fuente no oficial sobre Perú, la comisión con tarjeta de crédito va de 3,99 % a 4,99 % más IGV. Las tarifas vigentes deben verificarse en el centro de ayuda oficial. Además, el webhook de un servicio de pago exige una integración que no aporta valor sin cobros con comisión.

La versión original de esta decisión (link de pago y webhook) queda en el historial del repositorio.
