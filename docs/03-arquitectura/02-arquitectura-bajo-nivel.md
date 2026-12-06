# 9. Arquitectura de bajo nivel

## 9.1 Estructura de capas

```mermaid
flowchart TB
    P[Presentación: plantillas Django + HTMX] --> V[Vistas y formularios]
    V --> S[Servicios de aplicación]
    S --> D[Dominio: cuotas, ajustes, mora, liquidaciones]
    S --> I[Infraestructura: repositorios, correo, archivos, PDF]
    D --> M[(Modelos ORM - PostgreSQL)]
    I --> M
```

Reglas de dependencia:

- La presentación no contiene reglas de negocio.
- El dominio no importa Django ni servicios externos: recibe datos y devuelve resultados. Eso permite probarlo sin base de datos.
- La infraestructura implementa interfaces que el servicio de aplicación define (correo, archivos).

## 9.2 Módulos Django (apps)

| App | Responsabilidad | Requisitos |
|---|---|---|
| `cuentas` | Usuarios, roles, permisos, autenticación | RF-28, RF-29 |
| `inmuebles` | Propiedades, propietarios, inquilinos | RF-01 a RF-04 |
| `contratos` | Contratos, documentos, ajustes | RF-05, RF-06, RF-08 |
| `cobranza` | Cuotas, estados, mora, deuda | RF-07, RF-09, RF-14, RF-15 |
| `pagos` | Pagos en efectivo, comprobantes de transferencia, validación y anulación | RF-10 a RF-13, RF-16 |
| `liquidaciones` | Gastos, liquidaciones, PDF | RF-17 a RF-20 |
| `comunicaciones` | Recordatorios y correos | RF-21 a RF-23 |
| `reclamos` | Reclamos de mantenimiento | RF-24, RF-25 |
| `portal` | Vistas para inquilino (y propietario en fase 2) | RF-26, RF-27 |
| `auditoria` | Eventos de auditoría (solo inserción) | RF-30 |
| `tareas` | Endpoint protegido que ejecuta procesos periódicos (idempotentes) | RF-07, RF-08, RF-14, RF-21 |

## 9.3 Modelo de datos físico (tablas principales)

| Tabla | Claves e índices | Notas |
|---|---|---|
| `propietario` | PK `id`; índice por `documento` | |
| `propiedad` | PK `id`; FK `propietario_id`; índice por `propietario_id`, `estado` | |
| `inquilino` | PK `id`; índice único parcial por `documento` donde `activo = true` | RF-03 |
| `contrato` | PK `id`; FK `propiedad_id`, `inquilino_id`; índice `(propiedad_id, fecha_inicio, fecha_fin)` | Restricción de exclusión para RN-01 (sin solapamiento de fechas) |
| `ajuste_contrato` | PK `id`; FK `contrato_id`; índice `(contrato_id, fecha_vigencia)` | Solo inserción; porcentaje aplicado (RN-05) |
| `cuota` | PK `id`; FK `contrato_id`; **único** `(contrato_id, periodo)`; índice `(estado, fecha_vencimiento)` | Índice clave para mora (RNF-01) |
| `pago` | PK `id`; FK `inquilino_id`; campos `medio`, `numero_operacion`, `estado`; **único** `(medio, numero_operacion)` cuando `numero_operacion` no es nulo | Estados `reportado`, `confirmado`, `rechazado`, `anulado` (RN-09, RN-12) |
| `pago_cuota` | PK `(pago_id, cuota_id)`; importe aplicado | Pagos repartidos entre cuotas (RN-03). Se crea solo al confirmar |
| `gasto` | PK `id`; FK `propiedad_id`; índice `(propiedad_id, periodo)` | |
| `liquidacion` | PK `id`; FK `propietario_id`; **único** `(propietario_id, periodo)` | Inmutable tras aprobación (RN-10) |
| `reclamo` | PK `id`; FK `propiedad_id`, `contrato_id`; índice `(estado)` | |
| `documento` | PK `id`; `entidad_tipo`, `entidad_id`; `tipo` (contrato, DNI, comprobante, foto); `ruta_privada` | Acceso solo con URL firmada (RNF-10) |
| `evento_auditoria` | PK `id`; índice `(entidad, entidad_id)` y `(fecha)` | Solo inserción |
| `ejecucion_tarea` | PK `id`; **único** `(nombre, periodo)` | Registro de cada corrida de tareas periódicas; evita dobles ejecuciones (ADR-003) |

**Importes:** `numeric(14,2)`, moneda PEN. Nunca `float`.
**Fechas:** `date` para vencimientos, `timestamptz` para eventos.

## 9.4 Flujos clave

### Tarea diaria: cuotas, mora y recordatorios (UC-04, UC-05, UC-08)

1. Un Cron Trigger de Cloudflare (Worker) llama a `POST /api/tareas/diarias/` con un token de servicio guardado como secreto del Worker.
2. La aplicación registra la ejecución en `ejecucion_tarea`. Si el período ya fue procesado, responde sin repetir trabajo.
3. Genera cuotas del mes (día 1) con el importe vigente según el porcentaje del contrato (RN-02, RN-05). La restricción única `(contrato_id, periodo)` evita duplicados.
4. Marca mora sobre cuotas vencidas (RN-04).
5. Encola recordatorios respetando el límite diario de correos (RN-11, RNF-33).

### Pago por transferencia (UC-07, UC-18)

1. El inquilino elige cuotas y ve el importe exacto y los datos bancarios de la inmobiliaria.
2. Sube el comprobante y el número de operación. Se crea `pago` con estado `reportado` y `documento` tipo `comprobante`. El saldo no cambia (RN-12).
3. Si la pareja `(medio, numero_operacion)` ya existe, el sistema rechaza el reporte (RN-09).
4. El operador confirma. En una transacción: pasa el pago a `confirmado`, crea `pago_cuota`, actualiza estados de `cuota` y registra auditoría.
5. Se envía la confirmación por correo (RF-23).

### Pago en efectivo (UC-06)

Transacción única: crear `pago` en estado `confirmado`, crear `pago_cuota`, actualizar estados de `cuota`, insertar `evento_auditoria`. Si algo falla, no queda nada a medias.

## 9.5 Seguridad en capas

| Capa | Control |
|---|---|
| Red | HTTPS obligatorio y HSTS en Cloudflare (proxy, TLS, WAF); límite de tasa en login y carga de comprobantes; Turnstile en login, reclamos y reporte de pagos |
| Aplicación | Autenticación de Django, CSRF, escape automático de plantillas, permisos por objeto |
| Tareas | El endpoint `tareas` exige token de servicio; el token vive solo en secretos de Cloudflare y de Render |
| Datos | Filtros por propiedad o contrato en cada consulta de portal (RN-08); pruebas automáticas de autorización |
| Archivos | Bucket privado en R2; URL firmada de 5 minutos |
| Secretos | Variables de entorno del proveedor; ningún secreto en el repositorio |

## 9.6 Caché (preliminar, detallado en entregable 11)

- Caché de borde: Cloudflare CDN para estáticos y páginas sin datos personales. Caché de aplicación: caché de Django basada en base de datos. Sin Redis.
- Caché de fragmentos para listados de solo lectura, con invalidación al registrar o confirmar pagos y al cambiar contratos.
- Índices de 9.3 para consultas de mora y listados.
- Paginación obligatoria en todos los listados.

## 9.7 Escalado y límites del plan gratuito (preliminar, detallado en entregables 8 y 9)

- El diseño permite varias instancias web sin cambios de código (sesiones y caché fuera del proceso), pero el plan gratuito ofrece una sola instancia que se suspende tras 15 minutos sin tráfico (RNF-32).
- La base tiene un tope de 1 GB por proyecto. Al llegar al tope, Neon bloquea escrituras; por eso se monitorea el uso y se alerta al 80% (RNF-34).
- Escalar a un plan pago de Render o Neon no requiere cambiar el código: es una decisión de costo.
