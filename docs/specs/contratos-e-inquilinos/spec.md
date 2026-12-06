# Spec: Contratos, propiedades e inquilinos

- **Estado:** Aprobado (2026-12-06, el usuario eligió continuar con esta funcionalidad)
- **Requisitos:** RF-01, RF-02, RF-03, RF-04, RF-05
- **Reglas:** RN-01
- **Casos de uso:** UC-01, UC-02, UC-03 (ver `docs/02-analisis-y-diseno/01-casos-de-uso.md`)

## Problema

Hoy el contrato guarda el nombre del inquilino y la dirección como texto libre. Así no se puede saber qué inquilinos tienen contratos activos, a quién pertenece cada propiedad, ni evitar que dos contratos ocupen la misma propiedad en las mismas fechas.

## Comportamiento

- **Propietario:** nombre, documento, correo y teléfono. Puede tener varias propiedades.
- **Propiedad:** dirección y propietario obligatorio. Se da de baja (`activa = False`) sin borrarla; sus contratos anteriores se conservan.
- **Inquilino:** nombre, documento, correo y teléfono. Dos inquilinos **activos** no pueden tener el mismo documento. Al dar de baja a un inquilino, su documento queda libre.
- **Contrato:** vincula una propiedad y un inquilino, con fecha de inicio y fin, cuota inicial, porcentaje de ajuste y día de vencimiento.
  - La fecha de fin debe ser posterior a la de inicio.
  - Las fechas son inclusivas. Dos contratos de la misma propiedad no pueden compartir ningún día (RN-01). Un contrato que empieza el día siguiente al fin del anterior sí es válido.
  - Solo se puede registrar un contrato sobre una propiedad activa y con un inquilino activo.
  - Propiedades distintas no se bloquean entre sí por fechas.

## Criterios de aceptación

- [x] **CA-C01** Dos inquilinos activos con el mismo documento no se pueden guardar (RF-03).
- [x] **CA-C02** Si un inquilino se da de baja, otro inquilino activo puede usar su mismo documento (RF-03).
- [x] **CA-C03** Una propiedad no se puede guardar sin propietario (RF-04).
- [x] **CA-C04** Un contrato con fecha de fin anterior o igual a la de inicio se rechaza (RF-05).
- [x] **CA-C05** Dos contratos de la misma propiedad que comparten al menos un día se rechazan (RF-05, RN-01).
- [x] **CA-C06** Un contrato que empieza el día después del fin de otro contrato de la misma propiedad se acepta (RN-01).
- [x] **CA-C07** Contratos de propiedades distintas con las mismas fechas se aceptan (RN-01).
- [x] **CA-C08** No se puede registrar un contrato sobre una propiedad dada de baja (RF-01).
- [x] **CA-C09** Dar de baja una propiedad conserva sus contratos anteriores (RF-01).
- [x] **CA-C10** No se puede registrar un contrato con un inquilino dado de baja.

## Fuera de alcance

- Adjuntos de contrato y DNI en almacenamiento privado (RF-06, fase con Cloudflare R2).
- Honorarios del contrato (se definen con las liquidaciones).
- Roles y permisos (RF-29): la administración se hace desde el admin de Django en esta fase.
- Pantallas propias (HTMX): se usa el admin de Django; la interfaz se diseña en Stitch (entregable 7).

## Preguntas abiertas

- PA-10: ¿El documento del inquilino y del propietario es DNI en todos los casos, o también hay carné de extranjería y RUC? Por ahora es un texto libre.
