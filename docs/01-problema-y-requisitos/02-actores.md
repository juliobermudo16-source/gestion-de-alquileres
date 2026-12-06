# 2. Actores

## 2.1 Actores humanos

| ID | Actor | Descripción | Objetivos principales | Tipo |
|---|---|---|---|---|
| ACT-01 | Administrador de la inmobiliaria | Dueño o gerente. Configura la operación, aprueba liquidaciones y ve todos los indicadores | Controlar cobranzas, rentabilidad y cumplimiento | Principal |
| ACT-02 | Operador de la inmobiliaria | Empleado que carga propiedades, contratos y pagos, y atiende reclamos | Operar el día a día sin errores | Principal |
| ACT-03 | Inquilino | Persona que alquila una propiedad | Saber cuánto debe, cuándo vence, pagar y reclamar | Principal |
| ACT-04 | Propietario | Dueño de la propiedad que se alquila | Ver contratos, ingresos, gastos y liquidaciones | Secundario (fase 2, PA-06) |

## 2.2 Actores externos (sistemas)

| ID | Sistema | Rol en el sistema | Interacción |
|---|---|---|---|
| ACT-05 | Cuenta bancaria de la inmobiliaria | Recibe las transferencias de los inquilinos | Sin integración automática: el inquilino sube el comprobante y el operador lo valida |
| ACT-06 | Servicio de correo (Resend, plan gratuito) | Envía correos transaccionales | Recibe avisos de vencimiento, cambios de importe y confirmaciones |
| ACT-07 | Almacenamiento de archivos (Cloudflare R2, plan gratuito) | Guarda documentos privados | Recibe y entrega archivos con URL firmada y de vida corta |
| ACT-08 | Cloudflare Cron Trigger (Worker) | Ejecuta procesos periódicos | Llama al endpoint protegido que genera cuotas, detecta mora y dispara recordatorios |

## 2.3 Roles y permisos (resumen)

| Rol | Actor que lo ocupa | Permisos generales |
|---|---|---|
| Administrador | ACT-01 | Todo, incluido aprobar liquidaciones, gestionar usuarios y ajustes |
| Operador | ACT-02 | Carga y consulta de propiedades, contratos, pagos y reclamos. Sin aprobar liquidaciones ni gestionar usuarios |
| Inquilino | ACT-03 | Solo sus contratos, cuotas, pagos, comprobantes y reclamos |
| Propietario | ACT-04 | Solo sus propiedades, contratos, ingresos, gastos y liquidaciones publicadas |

Detalle de permisos por operación en [RF-29](03-requisitos-funcionales.md#rf-29).
