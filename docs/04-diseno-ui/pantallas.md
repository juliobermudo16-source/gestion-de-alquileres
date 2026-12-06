# 10. Diseño de interfaz — pantallas en Stitch

- **Herramienta:** Google Stitch (beta)
- **Proyecto:** "RentaAndes" (ID `15177369258512417273`)
- **Estado:** **implementado** el 2026-12-06. Las nueve pantallas están en Django con Tailwind y los tokens de Stitch (`backend/templates/rentaandes/_head.html`). Las acciones de alta y edición siguen en el admin de Django (botón «Registros»).

| # | Pantalla en Stitch | ID | Ruta en el sistema | Plantilla |
|---|---|---|---|---|
| 1 | Inicio de sesión | `2796756189842535951` | `/cuenta/ingresar/` | `portal/login.html` |
| 2 | Panel del administrador | `9409149086052233131` | `/panel/` | `panel/inicio.html` |
| 3 | Listado y ficha de propiedad | `2578349045874030303` | `/panel/propiedades/` | `panel/propiedades.html` |
| 4 | Ficha de contrato | `14692136375479843355` | `/panel/contratos/<id>/` | `panel/contrato.html` |
| 5 | Cuotas del mes | `12259781678124554907` | `/panel/cuotas/` | `panel/cuotas.html` |
| 6 | Ficha de inquilino | `14692136375479841323` | `/panel/inquilinos/<id>/` | `panel/inquilino.html` |
| 7 | Portal del inquilino | `13658150642057011128` | `/portal/` | `portal/inicio.html` |
| 8 | Pago por transferencia | `12783195852004776397` | `/portal/reportar/` | `portal/reportar.html` |
| 9 | Liquidación mensual del propietario | `4609069055390164638` | `/panel/liquidaciones/` | `panel/liquidaciones.html` |

Pantallas propias sin diseño en Stitch, con el mismo estilo: listado de contratos, listado de inquilinos, «Mis pagos» y «Mis reclamos» del portal.

Los prompts de abajo son los que se usaron de partida.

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

## Historial

- 2026-12-06: un primer intento por la API (proyecto `1436555728270875842`) devolvió IDs que no aparecían en la cuenta; se descartó.
- 2026-12-06: se generaron las nueve pantallas en el proyecto «RentaAndes» y se implementaron en Django; verificadas en el navegador con los datos de `manage.py cargar_demo`.
