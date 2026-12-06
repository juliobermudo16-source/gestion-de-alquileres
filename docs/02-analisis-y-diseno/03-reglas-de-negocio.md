# 7. Reglas de negocio

Las reglas son la fuente de verdad para el cálculo. Cualquier cambio en una regla requiere actualizar esta página y la spec de la funcionalidad afectada antes de tocar el código.

| ID | Regla | Requisitos afectados | Estado |
|---|---|---|---|
| RN-01 | Una propiedad tiene como máximo un contrato vigente en cada fecha. Un contrato nuevo no puede empezar antes de que termine el anterior | RF-05 | Propuesta |
| RN-02 | Cada contrato vigente genera una cuota el día 1 de cada mes. El vencimiento es el día 10 por defecto, configurable por contrato (si el día no existe en el mes, se usa el último día del mes) | RF-07 | Aprobada (PA-04) |
| RN-03 | Un pago se aplica a las cuotas abiertas en orden cronológico, de la más antigua a la más reciente. Lo que sobra queda como saldo a favor | RF-10, RF-11, RF-15 | Propuesta |
| RN-04 | Una cuota con saldo abierto después de su vencimiento genera mora: interés fijo mensual sobre el saldo vencido, con porcentaje configurado por la inmobiliaria. La mora no modifica el importe original de la cuota | RF-14, RF-15 | Aprobada (PA-03). Por confirmar: si el interés se cobra por mes completo o proporcional a los días |
| RN-05 | Un ajuste es un porcentaje fijo definido en el contrato y se aplica en la fecha de vigencia indicada. El importe anterior se conserva en el historial y nunca se sobrescribe | RF-08, RF-22 | Aprobada (PA-02) |
| RN-06 | Liquidación del propietario = total cobrado del período − gastos imputados − honorarios, donde honorarios = porcentaje definido en el contrato × total cobrado | RF-17, RF-20 | Aprobada (PA-05) |
| RN-07 | Un pago no se borra. Para corregir se anula con motivo obligatorio, y el saldo se recalcula | RF-16 | Propuesta |
| RN-08 | Un inquilino ve solo sus contratos, cuotas, pagos y reclamos. Un propietario ve solo sus propiedades y liquidaciones publicadas | RF-26, RF-27, RNF-08 | Propuesta |
| RN-09 | Un pago se identifica por medio y número de operación. Esa combinación es única: no se puede confirmar dos veces el mismo comprobante | RF-13 | Propuesta |
| RN-10 | Una liquidación aprobada es inmutable. Un error se corrige con un ajuste en la liquidación del período siguiente | RF-18 | Propuesta |
| RN-11 | Los recordatorios se envían una vez por cuota y antelación. El envío diario no supera 100 correos (límite gratuito): primero vencimientos del día, luego el resto | RF-21 | Propuesta |
| RN-12 | Un pago reportado o rechazado no modifica el saldo. Solo un pago confirmado por el operador afecta cuotas y deuda | RF-12, RF-13, RF-15 | Propuesta |
