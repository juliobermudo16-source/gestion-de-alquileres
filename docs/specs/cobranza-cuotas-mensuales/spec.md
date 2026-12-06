# Spec: Cuotas mensuales, ajuste por porcentaje y mora

- **Estado:** Aprobado (2026-12-06)
- **Requisitos:** RF-07, RF-08, RF-09, RF-14, RF-15, RNF-22, RNF-23
- **Reglas:** RN-02, RN-04, RN-05
- **Casos de uso:** UC-04, UC-05, UC-08
- **Decisiones aprobadas:** PA-01 (Perú, PEN), PA-02 (ajuste por porcentaje fijo en el contrato), PA-03 (interés fijo mensual por mora), PA-04 (cuota el día 1, vencimiento el día 10 por defecto)

## Problema

Las inmobiliarias calculan a mano cada cuota, cada ajuste y la mora. Eso genera importes incorrectos y deudas que nadie ve a tiempo.

## Comportamiento

### Generación mensual de cuotas (RN-02)

- Cada contrato vigente genera **una cuota por mes**, con período = año y mes.
- La cuota se genera el **día 1** de cada mes.
- El vencimiento es el **día 10** por defecto, configurable por contrato.
- Si el día de vencimiento no existe en el mes (por ejemplo el 31 en abril), el vencimiento es el **último día del mes**.
- La generación no crea cuotas después de la fecha de fin del contrato.
- Ejecutar la generación dos veces para el mismo período **no duplica** cuotas.

### Ajuste por porcentaje fijo (RN-05)

- Cada contrato tiene un porcentaje de ajuste y una **fecha de vigencia** de cada ajuste.
- Al llegar la vigencia, el nuevo importe = importe anterior × (1 + porcentaje), redondeado a 2 decimales (mitad hacia arriba).
- Cada ajuste se guarda en el historial con: fecha de vigencia, importe anterior, importe nuevo y porcentaje aplicado. **Nunca se sobrescribe ni se borra.**
- Un ajuste no modifica cuotas ya generadas. Solo afecta las cuotas de períodos posteriores a su vigencia.

### Estados de cuota (RF-09)

- **pendiente:** saldo igual al importe, sin pagos.
- **parcial:** hay pagos y saldo mayor que cero.
- **pagada:** saldo igual a cero.
- **vencida:** saldo mayor que cero y la fecha de proceso es posterior al vencimiento. Se marca al procesar la tarea diaria.

### Mora (RN-04)

- La mora es un **interés fijo mensual** sobre el saldo vencido, con porcentaje configurado por la inmobiliaria.
- La mora **no modifica el importe original** de la cuota. Se muestra aparte.
- **Supuesto por confirmar (PA-08):** la mora se cobra por cada **mes completo** de atraso. Un atraso parcial de un mes no genera mora.

### Deuda total (RF-15)

- Deuda total de un inquilino = suma de saldos abiertos de sus cuotas + mora acumulada.

## Criterios de aceptación

- [x] **CA-01** Dado un contrato vigente, cuando se genera el período de marzo, entonces existe exactamente una cuota de marzo con vencimiento el día 10 de marzo.
- [x] **CA-02** Dado que ya existe la cuota de marzo, cuando se vuelve a generar marzo, entonces no se crea otra cuota ni otro ajuste.
- [x] **CA-03** Dado un importe de S/ 1.000,00 y un ajuste del 5% con vigencia en el período siguiente, cuando se genera ese período, entonces la cuota es S/ 1.050,00 y el historial guarda 1.000,00 → 1.050,00 con el 5%.
- [x] **CA-04** Dado un importe de S/ 1.000,01 y un ajuste del 5%, entonces el importe nuevo es S/ 1.050,01 (redondeo mitad hacia arriba).
- [x] **CA-05** Dado un contrato con vencimiento configurado el día 31, cuando el mes tiene 30 días, entonces la cuota vence el día 30.
- [x] **CA-06** Dado una cuota sin pagos, entonces su estado es `pendiente`. Con un pago parcial, `parcial`. Con saldo cero, `pagada`.
- [x] **CA-07** Dado una cuota con saldo mayor que cero y una fecha de proceso posterior a su vencimiento, cuando se ejecuta la tarea diaria, entonces su estado pasa a `vencida`.
- [x] **CA-08** Dado un saldo vencido de S/ 1.000,00, interés mensual del 2% y un mes completo de atraso, entonces la mora es S/ 20,00 y la deuda total es S/ 1.020,00.
- [x] **CA-09** Dado que hay mora, entonces el importe original de la cuota no cambia.
- [x] **CA-10** Dado un contrato con fecha de fin anterior al período, entonces no se genera cuota para ese período.
- [x] **CA-11** Dado un ajuste registrado, entonces no puede editarse ni borrarse desde la aplicación (RF-30).

## Fuera de alcance

- Ajuste por IPC (se evaluará como mejora con su propio ADR).
- Registro de pagos y validación de comprobantes (spec aparte).
- Liquidaciones a propietarios (spec aparte).
- Recordatorios por correo (spec aparte).

## Preguntas abiertas

- **PA-08:** ¿La mora se cobra por mes completo de atraso, o proporcional a los días? Se usa mes completo hasta que se confirme.
- **PA-09:** ¿El redondeo de ajustes es mitad hacia arriba? Se usa ese criterio hasta confirmar.
