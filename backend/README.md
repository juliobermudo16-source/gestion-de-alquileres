# Backend: guía para correr en local

Sistema de gestión de alquileres (Django). Todo corre en tu máquina; para publicarlo, ver la [guía de despliegue](../docs/despliegue.md).

Desde la raíz del proyecto (`E:\GESTION DE ALQUILERES`) hay scripts de npm que llaman a los comandos de Django:

```powershell
npm run install:backend   # instala requirements.txt y requirements-dev.txt
npm run migrate           # aplica migraciones
npm run superuser         # crea el administrador
npm run dev               # servidor en http://127.0.0.1:8000
npm test                  # pruebas del backend
npm run check             # chequeo del proyecto y de migraciones pendientes
npm run demo              # carga datos de ejemplo (solo en una base vacía)
```

Los mismos comandos sin npm están más abajo.

## Primera vez

```powershell
cd "E:\GESTION DE ALQUILERES\backend"
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## Correr el sistema

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

- http://127.0.0.1:8000/ manda a cada uno a su lugar: el personal (`is_staff`) al panel y el inquilino a su portal.
- **Panel de la inmobiliaria:** http://127.0.0.1:8000/panel/ — indicadores, comprobantes por validar, cuotas del mes (generar y registrar pagos en efectivo), contratos y ajustes, inquilinos con su deuda y reclamos, y liquidaciones (generar, aprobar, publicar y PDF).
- **Registros (admin de Django):** http://127.0.0.1:8000/admin/ — alta y edición de propietarios, propiedades, inquilinos, contratos y gastos. El panel enlaza aquí con el botón «Registros».
- **Portal del inquilino:** http://127.0.0.1:8000/portal/ — el inquilino entra con un usuario que el admin vincula en el campo «usuario» de su ficha.

Las pantallas siguen el diseño de Stitch; ver [pantallas](../docs/04-diseno-ui/pantallas.md).

## Datos de demostración

Para recorrer las pantallas con datos sin tocar tu base, usa otra base con `DJANGO_DB_PATH`:

```powershell
$env:DJANGO_DB_PATH = "$PWD\demo.sqlite3"
$env:DJANGO_PRIVATE_MEDIA = "$PWD\almacen_demo"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py cargar_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Crea los usuarios `demo-admin` (panel) y `demo-inquilino` (portal). La contraseña está en `contratos/management/commands/cargar_demo.py` (o la que pongas en `DEMO_PASSWORD`). El comando solo corre en una base sin propiedades; con `DEBUG` apagado exige `DEMO_PASSWORD`. Cierra la terminal (o borra las dos variables) para volver a tu base normal.

## Pruebas

```powershell
.\.venv\Scripts\python.exe manage.py test
```

## Variables de entorno (opcionales en local)

| Variable | Para qué | Valor por defecto |
|---|---|---|
| `DJANGO_SECRET_KEY` | Clave secreta (obligatoria al publicar) | clave de desarrollo |
| `DJANGO_DEBUG` | `0` para apagar el modo depuración | `1` |
| `DJANGO_ALLOWED_HOSTS` | Dominios permitidos, separados por coma | vacío (con `DEBUG` acepta localhost) |
| `DJANGO_DB_PATH` | Otra base SQLite (por ejemplo, la de demostración) | `backend\db.sqlite3` |
| `DJANGO_PRIVATE_MEDIA` | Carpeta de comprobantes y documentos | `backend\almacen_privado` |
| `DJANGO_CSRF_ORIGENES` | Direcciones públicas con `https://`, separadas por coma | vacío |
| `DATABASE_URL` | PostgreSQL (Neon) en lugar de SQLite | vacío |
| `DOCUMENTOS_EN_BASE` | `1` guarda los comprobantes en la base | `1` si hay `DATABASE_URL` |
| `INMOBILIARIA_NOMBRE` | Nombre en los PDF y en la pantalla de pago | `Inmobiliaria (configurar nombre)` |
| `INMOBILIARIA_RUC` | RUC en los PDF y en la pantalla de pago | `00000000000` |
| `INMOBILIARIA_CUENTA` | Cuenta que ve el inquilino para transferir | `Cuenta bancaria (configurar)` |
| `INMOBILIARIA_CCI` | CCI interbancario (si está vacío no se muestra) | vacío |
| `MORA_TASA_MENSUAL` | Interés de mora en % por mes completo de atraso | `2` |
| `TAREAS_TOKEN` | Token del endpoint de tareas diarias | vacío (endpoint deshabilitado) |

Ejemplo en PowerShell, solo para la sesión actual:

```powershell
$env:INMOBILIARIA_NOMBRE = "Administradora Demo SAC"
$env:INMOBILIARIA_RUC = "20601234567"
```

## Dónde quedan los archivos

- Comprobantes y documentos privados: `backend\almacen_privado\` (no se sube a Git).
- Base de datos local: `backend\db.sqlite3` (no se sube a Git).

## Pendiente antes de publicar

- Completar nombre, RUC, cuenta, CCI y tasa de mora reales (PA-14, PA-03).
- Turnstile, copias de seguridad y despliegue (ver [entregables](../docs/entregables.md)).
