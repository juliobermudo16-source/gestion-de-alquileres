# Spec: Reclamos de mantenimiento

- **Estado:** Aprobado (2026-12-06, el usuario eligió continuar con esta funcionalidad)
- **Requisitos:** RF-24, RF-25
- **Reglas:** RN-08 (el inquilino ve solo sus reclamos; se aplica con el portal, fuera de esta spec)
- **Casos de uso:** UC-13, UC-14

## Problema

Hoy los pedidos de reparación llegan por WhatsApp o por teléfono y se pierden. No hay forma de saber qué reclamo está abierto, quién lo tomó ni desde cuándo.

## Comportamiento

- **Crear:** un reclamo tiene descripción y está asociado a un contrato. Su propiedad se toma del contrato. El contrato debe estar vigente en la fecha del reclamo (RF-24).
- **Estados:** `nuevo` → `en_curso` → `resuelto` → `cerrado`. Solo se avanza un paso por vez (RF-25).
- **Historial:** cada reclamo nuevo y cada cambio de estado deja un registro con fecha, estado anterior, estado nuevo y responsable. Los registros del historial no se editan ni se borran (RF-25, RF-30).
- **Responsable:** todo cambio de estado lo hace un usuario del sistema.

## Criterios de aceptación

- [x] **CA-R01** Un reclamo sin descripción (o con solo espacios) se rechaza.
- [x] **CA-R02** Un reclamo con fecha fuera de la vigencia del contrato se rechaza.
- [x] **CA-R03** Un reclamo nuevo nace en `nuevo` y queda registrado en el historial con su responsable.
- [x] **CA-R04** Un cambio de estado solo avanza al estado siguiente; saltear un paso se rechaza.
- [x] **CA-R05** Cada cambio de estado agrega un registro al historial con fecha, anterior, nuevo y responsable.
- [x] **CA-R06** Un registro del historial no se modifica ni se borra.
- [x] **CA-R07** La propiedad del reclamo es la del contrato asociado.
- [x] **CA-R08** Un cambio de estado sin responsable se rechaza.

## Fuera de alcance

- Fotos del reclamo: van en almacenamiento privado (RF-06, Cloudflare R2), en una spec aparte.
- Creación desde el portal del inquilino y Turnstile (RF-26, RNF de seguridad): se hace desde el admin por ahora.
- Notificaciones por correo al cambiar de estado.
- Reabrir un reclamo cerrado o resuelto.

## Preguntas abiertas

- PA-13: ¿Un reclamo resuelto puede volver a `en_curso` si el inquilino dice que sigue igual? Por ahora no está permitido; se crearía un reclamo nuevo.
