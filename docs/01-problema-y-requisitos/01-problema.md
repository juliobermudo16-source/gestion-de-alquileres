# 1. Identificación del problema

## 1.1 Contexto

Las administradoras de alquileres (propietarios individuales, inmobiliarias pequeñas y medianas, y administradoras de 150 a 1.000 propiedades) gestionan cuotas, ajustes, cobranzas y liquidaciones a propietarios con una combinación de **homebanking, sistemas de facturación y planillas**. La información queda dispersa y los cálculos se repiten a mano cada mes.

## 1.2 Problema

| # | Síntoma observado | Consecuencia |
|---|---|---|
| P1 | Cuotas y ajustes por índice se calculan a mano o en planillas | Errores de importe y reclamos de inquilinos |
| P2 | Deudas y vencimientos no están a la vista en un solo lugar | Mora detectada tarde |
| P3 | Liquidaciones a propietarios se arman manualmente | Demoras y rendiciones poco claras |
| P4 | Recordatorios y avisos de cambio de importe se envían a mano | Carga operativa y olvidos |
| P5 | Reclamos de mantenimiento sin seguimiento hasta el cierre | Inquilinos y propietarios insatisfechos |
| P6 | No hay historial confiable de cambios en contratos e importes | Imposible auditar qué se cambió, cuándo y por quién |

## 1.3 Objetivo general

Centralizar en un único sistema la gestión de propiedades, propietarios, inquilinos, contratos, cuotas, cobranzas, liquidaciones y reclamos, con cálculos automáticos, trazabilidad y acceso por rol.

## 1.4 Objetivos específicos y métricas

| ID | Objetivo | Métrica de éxito | Línea base |
|---|---|---|---|
| OE1 | Eliminar errores de cálculo en cuotas y ajustes | 0 diferencias frente al cálculo de referencia en la auditoría mensual | Por definir con el cliente |
| OE2 | Automatizar la liquidación mensual a propietarios | Liquidación generada automáticamente y revisable en ≤ 1 día hábil del cierre | Por definir |
| OE3 | Hacer visible la deuda y los vencimientos | Consultar la deuda de un inquilino en ≤ 2 clics desde el panel | Por definir |
| OE4 | Tener trazabilidad completa | 100% de cambios en contratos, ajustes y pagos quedan en el historial | 0% |
| OE5 | Reducir comunicaciones manuales | Recordatorios y avisos de importe enviados por el sistema, sin intervención | 0% |

## 1.5 Alcance

**Incluido (requisitos mínimos del proyecto):**

1. Propiedades, propietarios e inquilinos
2. Contratos con sus condiciones
3. Cuotas mensuales automáticas
4. Ajustes de alquiler con historial
5. Pagos parciales y saldos
6. Mora y vencimientos
7. Liquidaciones a propietarios
8. Recordatorios por correo
9. Reclamos de mantenimiento
10. Recibos en PDF
11. Roles y permisos
12. Historial de cambios

Además se incluye el **portal del inquilino** con registro de pagos por transferencia y comprobante, sin pasarela de cobro (ADR-005). El **portal del propietario** queda para fase 2 (prioridad COULD, PA-06).

**Fuera de alcance (se cotizan aparte):** portales independientes con diseño a medida, conciliación bancaria, facturación electrónica, integración con CRM, migración de datos históricos, reportes financieros avanzados y operación multisucursal.

## 1.6 Supuestos y restricciones

- Idioma de la interfaz: español.
- Un país y una moneda por instalación en la primera versión: **Perú, moneda PEN** (PA-01).
- Un único equipo de desarrollo, con estimación de 50 a 90 horas para la primera versión (Stack 1 de referencia).
- Los datos personales (DNI, contratos, comprobantes) se almacenan con acceso privado.
- Restricción de costo cero: solo servicios con plan gratuito, con Cloudflare como primera opción (DNS, CDN, WAF, Turnstile, Cron Triggers, R2). Ver ADR-006.

## 1.7 Preguntas abiertas

| ID | Pregunta | Impacto | Responsable |
|---|---|---|---|
| PA-01 | **Respondida:** Perú, moneda PEN. Aplica la Ley 29733 de protección de datos personales | Formato de importes y cumplimiento normativo (RNF-11) | Cliente |
| PA-02 | **Respondida:** porcentaje fijo definido en cada contrato | Modelo de ajustes (RN-05) | Cliente |
| PA-03 | **Respondida:** interés fijo mensual sobre el saldo vencido, con porcentaje configurable por la inmobiliaria | Cálculo de mora (RN-04) | Cliente |
| PA-04 | **Respondida:** cuotas generadas el día 1 de cada mes y vencimiento el día 10 por defecto, configurable por contrato | Generación automática (RF-07, RN-02) | Cliente |
| PA-05 | **Respondida:** honorarios como porcentaje definido en cada contrato | Liquidación (RN-06) | Cliente |
| PA-06 | **Respondida:** el portal del propietario queda para fase 2 | Alcance del portal propietario (RF-27) | Cliente |
| PA-07 | **Respondida y ajustada:** sin Mercado Pago (cobra comisión). Los pagos se hacen por transferencia con comprobante o en efectivo; el operador valida y registra | Flujo de pagos (RF-10, RF-12, RF-13) | Cliente |
