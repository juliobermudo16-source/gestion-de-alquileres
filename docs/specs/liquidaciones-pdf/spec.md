# Spec: PDF de liquidaciones

- **Estado:** Aprobado (2026-12-06, el usuario eligió continuar con esta funcionalidad)
- **Requisitos:** RF-19 (liquidaciones; los recibos quedan fuera)
- **Reglas:** RN-10
- **Casos de uso:** UC-11, paso 6
- **Decisiones:** ADR-007 (reportlab reemplaza a WeasyPrint para el PDF)

## Problema

Una liquidación aprobada hay que entregarla al propietario en un documento que se pueda imprimir y archivar. Hoy solo existe en el admin.

## Comportamiento

- Se genera el PDF de una liquidación **aprobada o publicada**. Una liquidación en borrador no tiene PDF: todavía puede cambiar.
- El PDF muestra:
  - Datos de la inmobiliaria: nombre y RUC, tomados de la configuración.
  - Propietario y período (por ejemplo, "marzo de 2026").
  - Cobrado del período, gastos, honorarios y **saldo a liquidar** (el neto).
  - Importes en soles con formato `S/ 1,650.00`.
- El PDF es el mismo para una liquidación aprobada que para una publicada: refleja sus importes congelados.

## Criterios de aceptación

- [x] **CA-P01** Una liquidación en borrador no genera PDF; se rechaza con `LiquidacionInvalida`.
- [x] **CA-P02** Una liquidación aprobada genera un PDF válido (empieza con `%PDF`).
- [x] **CA-P03** El PDF incluye el período en palabras y el saldo a liquidar.
- [x] **CA-P04** El PDF incluye cobrado, gastos y honorarios con formato de soles.
- [x] **CA-P05** El PDF incluye el nombre y el RUC de la inmobiliaria configurados.
- [x] **CA-P06** Una liquidación publicada también genera el PDF.
- [x] **CA-P07** En el admin, la acción "Descargar PDF" entrega el archivo `application/pdf` como adjunto para una liquidación aprobada o publicada.
- [x] **CA-P08** En el admin, la acción sobre un borrador o sobre más de una liquidación no entrega archivo y muestra un mensaje de error.

## Fuera de alcance

- Recibos individuales de pago (RF-19 también los menciona; van en otra spec).
- Envío del PDF por correo (RF-21 a RF-23).
- Descarga en lote (varias liquidaciones a la vez).
- Publicación al portal del propietario (RF-27, fase 2).
- Firma digital o código QR.

## Preguntas abiertas

- PA-14: el RUC y el nombre comercial salen de la configuración del proyecto (`INMOBILIARIA_NOMBRE`, `INMOBILIARIA_RUC`). Hay que completarlos con los datos reales de la inmobiliaria antes de entregar un PDF a un propietario.
