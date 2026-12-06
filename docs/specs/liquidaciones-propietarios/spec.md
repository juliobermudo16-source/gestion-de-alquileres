# Spec: Liquidaciones mensuales a propietarios

- **Estado:** Aprobado (2026-12-06, el usuario eligió continuar con esta funcionalidad)
- **Requisitos:** RF-17, RF-18, RF-20 (RF-19 PDF queda fuera de esta spec)
- **Reglas:** RN-06, RN-10, RN-12
- **Casos de uso:** UC-11
- **Decisiones aprobadas:** PA-05 (honorarios como porcentaje definido en cada contrato)

## Problema

Hoy cada propietario recibe su rendición armada a mano. Hay que sumar lo cobrado del mes, restar gastos y honorarios, y revisar el resultado antes de mostrárselo al propietario.

## Comportamiento

- **Cobrado del período:** suma de lo aplicado a cuotas por pagos **confirmados** con fecha dentro del mes, de todas las propiedades del propietario. Los pagos reportados, rechazados o anulados no cuentan (RN-12).
- **Gastos:** cada gasto pertenece a una propiedad y se imputa al mes de su fecha (RF-20). Un gasto de otro mes no descuenta.
- **Honorarios:** por cada pago aplicado, se cobra el porcentaje de honorarios de su contrato sobre el importe aplicado. Se redondea a centavos con ROUND_HALF_UP (RN-06).
- **Neto:** cobrado − gastos − honorarios.
- **Estados:** la liquidación nace en `borrador`. El administrador la aprueba (`aprobada`) y la publica (`publicada`). Solo una liquidación publicada es visible para el propietario (RF-18).
- **Recalcular:** generar de nuevo el mismo mes mientras es borrador recalcula los importes y no crea duplicados (UC-11, flujo A1).
- **Inmutabilidad:** una liquidación aprobada o publicada no se modifica ni se borra. Las correcciones van en el período siguiente (RN-10).

## Caso de referencia

Propietario con dos contratos en marzo de 2026:

| Concepto | Importe |
|---|---|
| Pago confirmado de contrato A (honorarios 5 %) el 05/03 | 1.000,00 |
| Pago confirmado de contrato B (honorarios 10 %) el 06/03 | 1.000,00 |
| Gasto de propiedad A el 15/03 | 200,00 |
| Gasto de propiedad A el 10/02 (otro mes, no cuenta) | 999,00 |

Resultado: cobrado 2.000,00; gastos 200,00; honorarios 50,00 + 100,00 = 150,00; **neto 1.650,00**.

## Criterios de aceptación

- [x] **CA-L01** Solo cuentan los pagos confirmados con fecha en el mes; reportados, rechazados y anulados no suman (RN-12).
- [x] **CA-L02** Los honorarios son el porcentaje del contrato sobre lo aplicado, redondeado a centavos (RN-06).
- [x] **CA-L03** Un gasto descuenta solo en el mes de su fecha (RF-20).
- [x] **CA-L04** El neto del caso de referencia es 1.650,00.
- [x] **CA-L05** Generar dos veces el mismo mes mientras es borrador no duplica la liquidación y recalcula los importes (UC-11, A1).
- [x] **CA-L06** Una liquidación aprobada no se modifica ni se borra (RN-10).
- [x] **CA-L07** Solo una liquidación publicada aparece para el propietario; borrador y aprobada no (RF-18).
- [x] **CA-L08** Solo se aprueba un borrador y solo se publica una liquidación aprobada.
- [x] **CA-L09** Un mes sin movimientos genera una liquidación con neto cero.
- [x] **CA-L10** Un contrato no acepta honorarios fuera de 0 a 100 %.

## Fuera de alcance

- PDF de liquidación y recibos (RF-19).
- Portal del propietario (RF-27, fase 2).
- Correcciones en el período siguiente (RN-10 solo se cubre con la regla de inmutabilidad).
- Pantallas propias: se usa el admin de Django por ahora.

## Preguntas abiertas

- PA-11: los gastos se imputan por fecha del gasto. Si la inmobiliaria prefiere imputarlos al mes de pago o de factura, hay que cambiar `Gasto.fecha`.
- PA-12: el cobrado se cuenta por fecha del pago, no por mes de la cuota. Si se prefiere por mes de la cuota, cambia el criterio de CA-L01.
