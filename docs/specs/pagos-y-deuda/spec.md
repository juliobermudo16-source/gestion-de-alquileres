# Spec: Pagos, imputación y deuda total

- **Estado:** Aprobado (2026-12-06, por continuar la implementación)
- **Requisitos:** RF-10, RF-11, RF-12, RF-13, RF-15, RF-16, RNF-09 (idempotencia de confirmación)
- **Reglas:** RN-03, RN-07, RN-09, RN-12
- **Casos de uso:** UC-06, UC-07, UC-10, UC-18
- **Decisiones aprobadas:** PA-07 (sin pasarela de cobro; transferencia con comprobante y efectivo), ADR-005

## Comportamiento

### Medios de pago

- **Efectivo (RF-10):** el operador registra el pago y queda confirmado de inmediato.
- **Transferencia (RF-12):** el inquilino reporta el pago con número de operación, fecha e importe. Queda en estado `reportado` y **no cambia el saldo** (RN-12).
- **Confirmación (RF-13):** el operador confirma el pago reportado y recién entonces se aplica a las cuotas.
- **Rechazo:** un pago reportado puede rechazarse. Queda `rechazado` y no cambia el saldo.

### Imputación (RN-03)

- Un pago confirmado se aplica a las cuotas con saldo, de la **más antigua a la más reciente**.
- Si el pago supera la deuda de todas las cuotas, el **excedente** queda como saldo a favor.

### Unicidad de transferencias (RN-09)

- Un mismo número de operación no puede reportarse dos veces. Si ya existe, el sistema rechaza el reporte.

### Anulación (RF-16, RN-07)

- Solo se anula un pago confirmado. El pago pasa a `anulado`, no se borra, y deja de contar en el saldo.

### Deuda total (RF-15)

- Deuda total = suma de saldos abiertos de las cuotas + mora acumulada − saldo a favor.
- La mora se calcula con el interés fijo mensual sobre el saldo de cada cuota vencida, por meses completos de atraso (PA-08).
- La mora **no modifica** el importe original de la cuota (RN-04, T-09).

## Criterios de aceptación

- [x] **CA-P01** Un pago en efectivo de S/ 1.500,00 con dos cuotas de S/ 1.000,00 cancela la primera y deja 500,00 en la segunda.
- [x] **CA-P02** Un pago parcial de S/ 400,00 deja saldo de S/ 600,00 en la cuota.
- [x] **CA-P03** Un pago que supera la deuda deja el excedente como saldo a favor.
- [x] **CA-P04** Una transferencia reportada no cambia el saldo.
- [x] **CA-P05** Al confirmar una transferencia reportada, el pago se aplica a las cuotas.
- [x] **CA-P06** Un pago rechazado no cambia el saldo.
- [x] **CA-P07** Reportar dos veces el mismo número de operación falla con error de duplicado.
- [x] **CA-P08** Un pago anulado deja de contar en el saldo y sigue en el historial.
- [x] **CA-P09** Deuda total de una cuota de S/ 1.000,00 vencida hace un mes completo, con interés del 2%, es S/ 1.020,00.
- [x] **CA-P10** Calcular la deuda no cambia el importe de la cuota.
