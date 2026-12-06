# 10. Diseño de interfaz — pantallas en Stitch

- **Herramienta:** Google Stitch (beta)
- **Proyecto:** "API Integration Setup" (ID `1436555728270875842`)
- **Estado:** **pendiente**. Las pantallas no aparecen en la cuenta del proyecto ni pudieron descargarse. Hay que generarlas desde la interfaz de Stitch con los prompts de esta página y registrar aquí el ID de cada una.

| Pantalla | Requisitos | Estado |
|---|---|---|
| Inicio de sesión | RF-28, RNF-20, RNF-36 | Pendiente |
| Panel del administrador | RF-09, RF-13, RF-14, RF-15, RF-29 | Pendiente |
| Ficha de inquilino | RF-09, RF-15, RF-24, RF-25 | Pendiente |
| Pago por transferencia con comprobante | RF-12, RF-23, RNF-19 | Pendiente |

## Prompts para copiar y pegar en Stitch

Generá una pantalla por vez y pegá el texto completo de cada bloque.

### 1. Inicio de sesión

```text
Pantalla de inicio de sesión en español para un sistema de gestión de alquileres de inmobiliarias en Perú. Campos de correo y contraseña, botón Ingresar, enlace para recuperar acceso, casilla de verificación anti-bots. Diseño limpio, sobrio y accesible (WCAG AA), responsive para celular y escritorio, paleta neutra con un color de acción.
```

### 2. Panel del administrador

```text
Panel del administrador en español de un sistema de gestión de alquileres en Perú, moneda PEN. Barra lateral con Propiedades, Inquilinos, Contratos, Pagos, Liquidaciones y Reclamos. Arriba, tarjetas de indicadores: cuotas cobradas del mes, saldo en mora, propiedades ocupadas. Tabla de cuotas vencidas con filtros, y una cola de comprobantes de transferencia pendientes de validar con botones Confirmar y Rechazar. Diseño limpio, responsive, accesible.
```

### 3. Ficha de inquilino

```text
Ficha de inquilino en español para un sistema de gestión de alquileres en Perú, moneda PEN. Encabezado con nombre, documento y propiedad alquilada. Tarjeta de deuda total con desglose de capital, mora y saldo a favor. Lista de cuotas con estado (pendiente, parcial, pagada, vencida), fechas de vencimiento y botón Registrar pago. Sección de comprobantes adjuntos y de reclamos de mantenimiento con su estado. Diseño limpio, responsive, accesible (WCAG AA).
```

### 4. Pago por transferencia con comprobante

```text
Pantalla en español para que un inquilino pague por transferencia bancaria en un sistema de gestión de alquileres en Perú, moneda PEN. Muestra el importe exacto a transferir de las cuotas seleccionadas y los datos bancarios de la inmobiliaria con botón Copiar. Formulario para subir el comprobante (PDF o imagen de hasta 5 MB), número de operación, fecha e importe, con aviso de que el pago queda pendiente de validación. Diseño limpio, responsive, accesible (WCAG AA).
```

## Registro de IDs

Completar después de generar cada pantalla en la interfaz de Stitch:

| Pantalla | ID en Stitch | Fecha | Verificada visualmente |
|---|---|---|---|
| Inicio de sesión | | | No |
| Panel del administrador | | | No |
| Ficha de inquilino | | | No |
| Pago por transferencia con comprobante | | | No |

Historial: el 2026-12-06 se intentó generar estas pantallas por la API. Los IDs que devolvió la API (`9ca2fa51…`, `9b315417…`, `a9f9d482…`, `e547f57b…`) no aparecen en la cuenta del proyecto, así que no se usan.
