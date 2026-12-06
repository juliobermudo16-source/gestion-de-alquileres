# 5. Casos de uso

## 5.1 Diagrama de contexto

```mermaid
flowchart LR
    ADM[Administrador] --> SYS((Sistema de gestión de alquileres))
    OPE[Operador] --> SYS
    INQ[Inquilino] --> SYS
    PRO[Propietario - fase 2] -.-> SYS
    SYS --> MAIL[Resend - correo]
    SYS --> FILES[Cloudflare R2 - archivos privados]
    CRON[Cloudflare Cron Trigger] -->|llamada protegida| SYS
    INQ -.->|transferencia fuera del sistema| BANCO[Cuenta bancaria de la inmobiliaria]
```

## 5.2 Lista de casos de uso

| ID | Caso de uso | Actor principal | Requisitos |
|---|---|---|---|
| UC-01 | Gestionar propiedades | Operador / Administrador | RF-01, RF-04 |
| UC-02 | Gestionar propietarios e inquilinos | Operador / Administrador | RF-02, RF-03 |
| UC-03 | Registrar contrato | Operador | RF-05, RF-06 |
| UC-04 | Generar cuotas mensuales | Tarea programada | RF-07 |
| UC-05 | Aplicar ajuste de alquiler | Tarea programada / Administrador | RF-08, RF-22 |
| UC-06 | Registrar pago manual (efectivo) | Operador | RF-10, RF-11, RF-23 |
| UC-07 | Pagar por transferencia y subir comprobante | Inquilino | RF-12, RF-23 |
| UC-18 | Validar comprobante de transferencia | Operador | RF-13, RF-23 |
| UC-08 | Detectar mora y vencimientos | Tarea programada | RF-14, RF-21 |
| UC-09 | Consultar deuda propia | Inquilino | RF-15, RF-26 |
| UC-10 | Anular pago | Administrador | RF-16, RF-30 |
| UC-11 | Generar liquidación a propietario | Administrador | RF-17, RF-18, RF-19 |
| UC-12 | Registrar gasto de propiedad | Operador | RF-20 |
| UC-13 | Crear reclamo de mantenimiento | Inquilino | RF-24, RF-25 |
| UC-14 | Dar seguimiento a reclamo | Operador / Propietario (fase 2) | RF-25 |
| UC-15 | Consultar liquidaciones y contratos | Propietario (fase 2) | RF-27 |
| UC-16 | Gestionar usuarios y permisos | Administrador | RF-28, RF-29 |
| UC-17 | Consultar historial de cambios | Administrador | RF-30 |

## 5.3 Especificación de casos de uso principales

### UC-06 — Registrar pago manual (efectivo)

- **Actor principal:** Operador
- **Precondición:** la cuota existe y tiene saldo pendiente.
- **Flujo principal:**
  1. El operador busca al inquilino o a la propiedad.
  2. El sistema muestra cuotas abiertas con su saldo y su estado.
  3. El operador ingresa importe, medio (efectivo) y fecha.
  4. El sistema aplica el pago a las cuotas más antiguas primero (RN-03).
  5. El sistema recalcula estados y saldo, y registra el evento de auditoría.
  6. El sistema envía la confirmación al inquilino (RF-23).
- **Flujos alternativos:**
  - A1: el importe supera la deuda → el sistema pide confirmación y registra el excedente como saldo a favor.
  - A2: el importe es menor que la cuota más antigua → se aplica parcial y la cuota queda "parcial".
- **Postcondición:** saldo y estados coherentes; el pago queda en el historial como `confirmado`.

### UC-07 — Pagar por transferencia y subir comprobante

- **Actor principal:** Inquilino
- **Precondición:** el inquilino tiene acceso al portal y una deuda abierta.
- **Flujo principal:**
  1. El inquilino consulta su deuda (UC-09).
  2. Elige las cuotas a pagar; el sistema muestra el importe exacto y los datos bancarios de la inmobiliaria.
  3. El inquilino hace la transferencia desde su banco, fuera del sistema.
  4. El inquilino sube el comprobante e informa número de operación, fecha e importe (RF-12).
  5. El sistema registra el pago en estado `reportado`. El saldo no cambia todavía (RN-12).
  6. El operador valida el comprobante (UC-18).
- **Flujos alternativos:**
  - A1: el número de operación ya existe para ese medio → el sistema rechaza el reporte (RN-09).
  - A2: el importe informado no coincide con el de la transferencia → el operador confirma por el importe real o rechaza.
- **Postcondición:** el pago queda `reportado` hasta su validación.

### UC-18 — Validar comprobante de transferencia

- **Actor principal:** Operador
- **Precondición:** existe un pago en estado `reportado`.
- **Flujo principal:**
  1. El operador revisa el comprobante adjunto y los datos informados.
  2. Confirma el pago: el sistema lo aplica a las cuotas (RN-03), recalcula estados y registra auditoría.
  3. El sistema envía la confirmación al inquilino (RF-23).
- **Flujos alternativos:**
  - A1: el comprobante no corresponde → el operador rechaza el pago con motivo; el saldo no cambia.
- **Postcondición:** pago `confirmado` o `rechazado`; saldos coherentes.

### UC-11 — Generar liquidación a propietario

- **Actor principal:** Administrador
- **Precondición:** el mes contable está cerrado (cuotas generadas y pagos del período confirmados).
- **Flujo principal:**
  1. El sistema calcula, por propiedad, el cobrado del período (solo pagos `confirmado`).
  2. Resta los gastos imputados al período (RF-20).
  3. Resta los honorarios según RN-06.
  4. Genera la liquidación en borrador y la muestra al administrador.
  5. El administrador revisa y aprueba (RF-18).
  6. El sistema genera el PDF (RF-19). Si el portal del propietario está activo (fase 2), lo publica.
- **Flujos alternativos:**
  - A1: el administrador detecta un error → corrige el gasto o pago y el sistema recalcula el borrador.
- **Postcondición:** liquidación aprobada e inmutable.

### UC-08 — Detectar mora y vencimientos

- **Actor principal:** Tarea programada (Cloudflare Cron Trigger)
- **Frecuencia:** diaria, a la hora configurada.
- **Flujo principal:**
  1. Busca cuotas con saldo y fecha de vencimiento anterior a hoy.
  2. Las marca como "vencidas" y calcula el interés de mora (RN-04).
  3. Encola recordatorios según la antelación configurada (RF-21), respetando el límite diario de correos (RNF-33).
- **Postcondición:** cada recordatorio se envía una sola vez por cuota y antelación.
