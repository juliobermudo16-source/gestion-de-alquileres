# 4. Requisitos no funcionales

Cada requisito tiene una métrica medible. Las métricas de rendimiento se verifican con las pruebas de carga en k6 (entregable 13).

## 4.1 Rendimiento

| ID | Requisito | Métrica objetivo | Verificación |
|---|---|---|---|
| RNF-01 | Las páginas de listado responden rápido con volumen real | p95 < 500 ms en listados de hasta 150 propiedades y 1.500 cuotas abiertas | k6 + medición en APM |
| RNF-02 | La generación mensual de cuotas y el cálculo de mora no bloquean la operación | 1.000 propiedades procesadas en < 5 min, fuera del horario pico | Prueba de carga del job |
| RNF-03 | Respuesta al reportar un comprobante | p95 < 800 ms para registrar el reporte (sin contar la subida del archivo) | k6 |

## 4.2 Disponibilidad y recuperación

| ID | Requisito | Métrica objetivo |
|---|---|---|
| RNF-04 | Disponibilidad del servicio web | Sin garantía en plan gratuito; objetivo del piloto: disponible en horario de atención (ver RNF-32) |
| RNF-05 | Copias de seguridad de la base de datos | Copia lógica diaria (pg_dump) en almacenamiento privado de Cloudflare R2, retención 30 días |
| RNF-06 | Recuperación ante desastre | RPO ≤ 24 h; RTO ≤ 1 día (restauración manual desde la última copia) |

## 4.3 Seguridad y privacidad

| ID | Requisito | Métrica / criterio |
|---|---|---|
| RNF-07 | Autenticación robusta | Contraseñas con hash (Argon2 o bcrypt); bloqueo temporal tras 5 intentos fallidos |
| RNF-08 | Aislamiento de datos por usuario y rol | Pruebas automáticas de autorización: ningún usuario accede a recursos de otro rol o de otro inquilino/propietario |
| RNF-09 | Comunicación cifrada | HTTPS obligatorio (HSTS) en todos los dominios y subdominios |
| RNF-10 | Documentos privados | Sin acceso público; URL firmada con vencimiento ≤ 5 minutos |
| RNF-11 | Protección de datos personales | Cumple la Ley 29733 de Protección de Datos Personales (Perú); mínimo de datos necesarios; derecho de acceso y rectificación |
| RNF-12 | Secretos fuera del código | Credenciales en variables de entorno del proveedor; ningún secreto en el repositorio |
| RNF-13 | Protección básica de la aplicación | Protección CSRF, escape de salida en plantillas, límite de tasa en login y carga de comprobantes (RNF-36) |
| RNF-14 | Auditoría inmutable | Registro de quién, qué, cuándo y valores anterior/nuevo; solo inserción |

## 4.4 Escalabilidad

| ID | Requisito | Métrica objetivo | Referencia |
|---|---|---|---|
| RNF-15 | Escalado horizontal del backend y del frontend | Aumentar instancias sin cambios de código | Entregable 8 |
| RNF-16 | Crecimiento de volumen sin rediseño | Sin cambios de arquitectura desde 1 hasta 1.000 propiedades | Entregable 8 |
| RNF-17 | Escalado de la base de datos | Índices por contrato, mes y estado; particionado o archivado de cuotas históricas cuando supere el umbral definido | Entregable 9 |

## 4.5 Usabilidad y accesibilidad

| ID | Requisito | Métrica / criterio |
|---|---|---|
| RNF-18 | Interfaz en español, con formatos de moneda y fecha locales | Revisión por el cliente en el piloto |
| RNF-19 | Diseño responsive | Funcional en pantallas de 360 px a escritorio; el inquilino opera bien desde el celular |
| RNF-20 | Accesibilidad | Cumplimiento de WCAG 2.1 nivel AA en formularios y navegación |
| RNF-21 | Pocas acciones para tareas frecuentes | Registrar un pago en ≤ 3 interacciones desde el listado de cuotas |

## 4.6 Mantenibilidad y calidad

| ID | Requisito | Métrica objetivo |
|---|---|---|
| RNF-22 | Cobertura de pruebas unitarias | ≥ 80% en el módulo de cálculo (cuotas, ajustes, mora, liquidaciones) y ≥ 60% global |
| RNF-23 | Desarrollo guiado por especificación | Toda funcionalidad tiene spec aprobada en `docs/specs/` antes de su implementación |
| RNF-24 | Trazabilidad | Cada prueba automática referencia el ID de requisito que verifica |
| RNF-25 | Documentación técnica actualizada | El despliegue no se aprueba si la spec y la implementación difieren |

## 4.7 Observabilidad y operación

| ID | Requisito | Métrica / criterio |
|---|---|---|
| RNF-26 | Logs estructurados | Cada error incluye identificador de solicitud, usuario y ruta, sin datos personales en claro |
| RNF-27 | Alertas | Aviso si el error rate supera 2% durante 5 minutos o si el job diario no termina |
| RNF-28 | Despliegue automatizado | Cada cambio en la rama principal pasa por CI/CD antes de producción (entregable 12) |

## 4.8 Localización y compatibilidad

| ID | Requisito | Criterio |
|---|---|---|
| RNF-29 | Zona horaria de Perú | Vencimientos y mora calculados en America/Lima |
| RNF-30 | Navegadores | Últimas dos versiones de Chrome, Edge, Firefox y Safari |
| RNF-31 | Moneda | Soles (PEN) en la primera versión; importes con dos decimales |

## 4.9 Restricciones del plan gratuito y controles de borde

| ID | Restricción | Tratamiento |
|---|---|---|
| RNF-32 | Arranque en frío del servicio web (Render) | Suspensión tras 15 min sin tráfico; la primera carga tarda hasta ~1 min. Aceptado para el piloto |
| RNF-33 | Límite de correos (Resend) | 100 por día y 3.000 al mes. Se priorizan los vencimientos del día |
| RNF-34 | Tope de almacenamiento de la base (Neon) | 1 GB por proyecto. Alerta al 80%. Al llegar al tope se bloquean escrituras |
| RNF-35 | Límites de Cloudflare | 5 Cron Triggers por cuenta; las tareas se diseñan en 1 a 3 disparadores diarios (ADR-003) |
| RNF-36 | Protección de borde | Turnstile (gratuito) en login, registro de reclamos y reporte de pago; reglas de límite de tasa de WAF en login y carga de comprobantes |
