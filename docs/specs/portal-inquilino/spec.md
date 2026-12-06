# Spec: Portal del inquilino

- **Estado:** Aprobado (2026-12-06, el usuario eligió continuar con esta funcionalidad)
- **Requisitos:** RF-12, RF-24, RF-26, RNF-08 (aislamiento por inquilino)
- **Reglas:** RN-08, RN-12
- **Casos de uso:** UC-07, UC-13
- **Decisiones:** ADR-005 (pago por transferencia con comprobante, sin pasarela)

## Problema

El inquilino hoy depende de llamar o escribir para saber cuánto debe, a qué cuotas pagar o dónde transferir. Tampoco tiene forma de avisar que ya pagó ni de reportar un problema con su departamento.

## Comportamiento

- **Acceso:** el inquilino entra con su usuario. Cada usuario se vincula a un inquilino. Sin sesión, va a la pantalla de ingreso. Un usuario sin inquilino vinculado recibe 403.
- **Inicio:** muestra
  - saldo pendiente de sus cuotas (sin mora todavía),
  - cuotas abiertas con importe, saldo y vencimiento,
  - cuenta bancaria de la inmobiliaria con el importe exacto a transferir.
- **Reportar transferencia (RF-12):** el inquilino elige un contrato y carga importe, fecha y número de operación. El pago queda `reportado` y **no cambia el saldo** hasta que el operador lo confirme (RN-12). Un número de operación repetido se rechaza con un mensaje claro (RN-09).
- **Mis pagos:** lista sus pagos reportados, confirmados, rechazados o anulados.
- **Reclamos (RF-24):** el inquilino ve sus reclamos y puede crear uno nuevo sobre uno de sus contratos vigentes.
- **Aislamiento (RNF-08):** nunca ve ni reporta sobre contratos, cuotas, pagos o reclamos de otro inquilino. Un contrato ajeno responde 404.

## Criterios de aceptación

- [x] **CA-I01** Sin sesión, la pantalla del portal redirige a la pantalla de ingreso.
- [x] **CA-I02** Un usuario sin inquilino vinculado recibe 403.
- [x] **CA-I03** El inicio muestra el saldo y las cuotas abiertas del inquilino, y no las de otro.
- [x] **CA-I04** El inicio muestra los datos de la cuenta bancaria configurada.
- [x] **CA-I05** Reportar una transferencia crea un pago `reportado` y no cambia el saldo de las cuotas (RN-12).
- [x] **CA-I06** No se puede reportar un pago sobre un contrato de otro inquilino; responde 404 (RNF-08).
- [x] **CA-I07** Un importe igual o menor a cero se rechaza.
- [x] **CA-I08** Un número de operación repetido muestra un error y no crea pago (RN-09).
- [x] **CA-I09** "Mis pagos" lista solo los pagos propios.
- [x] **CA-I10** "Mis reclamos" lista solo los reclamos propios.
- [x] **CA-I11** Crear un reclamo sobre un contrato propio lo registra en `nuevo` con su responsable (RF-24).

## Fuera de alcance

- Turnstile en el ingreso y al reportar pagos (RNF de seguridad): se agrega al desplegar en Cloudflare.
- Carga de la foto o del comprobante: el comprobante se guarda en almacenamiento privado (RF-06, R2) en una spec aparte.
- Alta de usuarios para inquilinos y recuperación de contraseña (RF-28): hoy el administrador crea el usuario y lo vincula desde el admin.
- Diseño visual: la interfaz se rediseña a partir de los prompts de Stitch (entregable 7).

## Preguntas abiertas

- PA-15: ¿El saldo que muestra el portal debe incluir mora? Hoy muestra solo el saldo de cuotas. La mora (RN-04) se sumará cuando se confirme PA-03 por mes completo o proporcional.
