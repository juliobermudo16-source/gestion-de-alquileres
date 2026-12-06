# 3. Requisitos funcionales

Prioridad según MoSCoW: **M** = Must (obligatorio para la primera versión), **S** = Should, **C** = Could (opcional).

Cada requisito tiene un criterio de aceptación verificable. Ese criterio es la base de las pruebas unitarias, de integración y E2E (entregables 5 y 6).

## 3.1 Propiedades, propietarios e inquilinos

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-01 | El sistema permite crear, editar, listar y dar de baja propiedades (dirección, tipo, superficie, estado) | ACT-01, ACT-02 | M | Una propiedad dada de baja no aparece en nuevos contratos y conserva su historial |
| RF-02 | El sistema permite registrar propietarios con datos de contacto y de cobro | ACT-01, ACT-02 | M | Un propietario puede tener varias propiedades |
| RF-03 | El sistema permite registrar inquilinos con datos de contacto y documento | ACT-01, ACT-02 | M | No se permiten dos inquilinos activos con el mismo documento |
| RF-04 | El sistema vincula propiedades con propietarios y con contratos | ACT-01, ACT-02 | M | Toda propiedad activa tiene un propietario asignado |

## 3.2 Contratos y documentos

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-05 | El sistema registra contratos con monto inicial, fecha de inicio y fin, día de vencimiento de cuota, porcentaje de ajuste y fecha de vigencia, y honorarios | ACT-02 | M | Un contrato no puede solaparse con otro vigente en la misma propiedad (RN-01) |
| RF-06 | El sistema permite adjuntar contrato, DNI y otros documentos en almacenamiento privado | ACT-02, ACT-03 | M | Solo los usuarios autorizados obtienen el archivo, mediante URL firmada con vencimiento corto |
| RF-07 | El sistema genera automáticamente las cuotas mensuales de cada contrato vigente | ACT-08 | M | Cada contrato vigente tiene exactamente una cuota por mes, sin duplicados aun si el proceso se ejecuta dos veces |

## 3.3 Ajustes, cuotas y mora

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-08 | El sistema aplica los ajustes de alquiler según el método del contrato y guarda cada valor en el historial | ACT-01, ACT-08 | M | Cada cambio de importe queda con fecha, valor anterior, valor nuevo y responsable |
| RF-09 | El sistema muestra el estado de cada cuota: pendiente, parcial, pagada o vencida | ACT-02, ACT-03 | M | El estado se recalcula al registrar un pago o al cruzar la fecha de vencimiento |
| RF-14 | El sistema detecta cuotas vencidas y marca la mora diariamente | ACT-08 | M | Una cuota no pagada en su totalidad al vencimiento pasa a "vencida" al día siguiente |
| RF-15 | El sistema calcula la deuda total de cada inquilino (capital, mora y saldos) | ACT-02, ACT-03 | M | La deuda mostrada coincide con la suma de saldos de sus cuotas abiertas (RN-03, RN-04) |

## 3.4 Pagos y cobros

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-10 | El sistema permite registrar un pago manual (efectivo, transferencia) | ACT-02 | M | El pago queda asociado a una o más cuotas y actualiza el saldo |
| RF-11 | El sistema admite pagos parciales y mantiene el saldo pendiente | ACT-02, ACT-03 | M | La suma de pagos aplicados nunca supera el importe de la cuota sin dejar saldo sin registrar |
| RF-12 | El inquilino ve los datos bancarios de la inmobiliaria y el importe exacto de sus cuotas, y sube el comprobante de transferencia con número de operación, fecha e importe. Protegido con Turnstile | ACT-03 | M | El pago queda en estado `reportado` y no modifica el saldo hasta su confirmación (RN-12) |
| RF-13 | El operador valida el comprobante y lo confirma o lo rechaza | ACT-02 | M | Un mismo número de operación y medio no puede confirmarse dos veces (RN-09) |
| RF-16 | El sistema anula pagos con motivo obligatorio, sin borrarlos | ACT-01 | M | Un pago anulado deja de contar en el saldo y queda en el historial |

## 3.5 Liquidaciones, recibos y reportes

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-17 | El sistema genera la liquidación mensual de cada propietario: cobrado menos gastos menos honorarios (RN-06) | ACT-01, ACT-08 | M | El total de la liquidación coincide con el cálculo de referencia para un caso de prueba |
| RF-18 | El sistema aprueba y publica liquidaciones antes de que estén visibles al propietario | ACT-01 | M | Una liquidación en borrador no es visible para el propietario |
| RF-19 | El sistema genera recibos y liquidaciones en PDF | ACT-01, ACT-02 | M | El PDF incluye período, importes, saldo y datos de la inmobiliaria |
| RF-20 | El sistema registra gastos asociados a una propiedad (reparaciones, impuestos, servicios) | ACT-02 | S | Cada gasto descuenta de la liquidación del mes en que se imputa |

## 3.6 Comunicaciones

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-21 | El sistema envía recordatorios de vencimiento según la antelación configurada | ACT-06, ACT-08 | M | Cada recordatorio se envía una sola vez por cuota y antelación, sin superar 100 correos diarios (RNF-33) |
| RF-22 | El sistema avisa por correo cada cambio de importe | ACT-06 | M | El correo incluye importe anterior, nuevo y fecha de vigencia |
| RF-23 | El sistema envía confirmación al inquilino cuando un pago queda registrado | ACT-06 | M | La confirmación se envía solo después de registrar el pago |

## 3.7 Reclamos de mantenimiento

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-24 | El inquilino crea un reclamo con descripción y fotos | ACT-03 | M | El reclamo queda asociado a la propiedad y al contrato vigente |
| RF-25 | El sistema hace seguimiento del reclamo por estados (nuevo, en curso, resuelto, cerrado) con historial | ACT-02, ACT-03, ACT-04 | M | Cada cambio de estado queda registrado con fecha y responsable |

## 3.8 Portales

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-26 | **Portal del inquilino:** ver deuda, vencimientos, comprobantes y reclamos propios | ACT-03 | M | El inquilino no ve datos de otros inquilinos (RNF-08) |
| RF-27 | **Portal del propietario:** ver contratos, ingresos, gastos y liquidaciones publicadas | ACT-04 | C (fase 2) | El propietario solo ve sus propiedades y liquidaciones publicadas |

## 3.9 Seguridad, roles y auditoría

| ID | Requisito | Actor | Prioridad | Criterio de aceptación |
|---|---|---|---|---|
| RF-28 | Autenticación con correo y contraseña, con recuperación de acceso | Todos | M | Una cuenta bloqueada tras intentos fallidos repetidos (RNF-07) |
| RF-29 | Gestión de roles y permisos (administrador, operador, inquilino, propietario) | ACT-01 | M | Cada rol ve solo las operaciones de su matriz de permisos (sección 2.3) |
| RF-30 | Historial de cambios de auditoría sobre contratos, ajustes, pagos y liquidaciones | ACT-01 | M | Ningún registro de auditoría puede editarse ni borrarse desde la aplicación |

