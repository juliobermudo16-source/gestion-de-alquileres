# Backend: guía para correr en local

Sistema de gestión de alquileres (Django). Todo corre en tu máquina; el despliegue (Render, Cloudflare, Neon) queda para después.

Desde la raíz del proyecto (`E:\GESTION DE ALQUILERES`) hay scripts de npm que llaman a los comandos de Django:

```powershell
npm run install:backend   # instala requirements.txt y requirements-dev.txt
npm run migrate           # aplica migraciones
npm run superuser         # crea el administrador
npm run dev               # servidor en http://127.0.0.1:8000
npm test                  # 106 pruebas del backend
npm run check             # chequeo del proyecto y de migraciones pendientes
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

- Admin: http://127.0.0.1:8000/admin/ (ahí se cargan propietarios, propiedades, inquilinos, contratos, gastos y liquidaciones).
- Portal del inquilino: http://127.0.0.1:8000/portal/ (el inquilino ingresa con un usuario que el admin vincula en el campo "usuario" de su ficha).

## Pruebas

```powershell
.\.venv\Scripts\python.exe manage.py test
```

## Variables de entorno (opcionales en local)

| Variable | Para qué | Valor por defecto |
|---|---|---|
| `INMOBILIARIA_NOMBRE` | Nombre en los PDF | `Inmobiliaria (configurar nombre)` |
| `INMOBILIARIA_RUC` | RUC en los PDF | `00000000000` |
| `INMOBILIARIA_CUENTA` | Cuenta que ve el inquilino para transferir | `Cuenta bancaria (configurar)` |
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

- Completar nombre, RUC y cuenta real (PA-14).
- Pantallas definitivas desde Stitch (entregable 7).
- Turnstile, copias de seguridad y despliegue (ver [entregables](../docs/entregables.md)).
