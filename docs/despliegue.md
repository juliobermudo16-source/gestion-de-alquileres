# Despliegue en Cloudflare

Hay dos formas de publicar el sistema. El **túnel** está listo en minutos y sirve de respaldo para una exposición. El **despliegue fijo** queda en línea aunque la PC esté apagada. Las dos son gratuitas.

```text
Túnel:   visitante → Cloudflare (trycloudflare.com) → Django en esta PC
Fijo:    visitante → Cloudflare Worker (workers.dev) → Django en Render → PostgreSQL en Neon
                     └ sirve los estáticos y ejecuta la tarea diaria
```

Django no corre dentro de Cloudflare porque su adaptador no admite transacciones, que los pagos necesitan ([ADR-006](03-arquitectura/adr/ADR-006-servicios-gratuitos.md)).

## A. Túnel (respaldo para la exposición)

1. Instala `cloudflared` una sola vez y vuelve a abrir la terminal:

   ```powershell
   winget install --id Cloudflare.cloudflared
   ```

2. Publica:

   ```powershell
   npm run tunel
   ```

La terminal muestra los usuarios, la contraseña y un enlace que termina en `trycloudflare.com`. Con `Ctrl+C` se cierra.

- La PC debe quedar encendida y la terminal abierta. El enlace cambia en cada ejecución.
- Usa una base de demostración aparte (`backend\tunel.sqlite3`); no toca la tuya.
- Corre en modo producción: depuración apagada, HTTPS y cookies seguras.

## B. Despliegue fijo

El código tiene que estar en GitHub antes de empezar.

### 1. Base de datos en Neon

1. Crea una cuenta en <https://neon.tech> y un proyecto en la región **AWS US East 2 (Ohio)**.
2. Copia la cadena de conexión, que empieza con `postgresql://`. Es una contraseña: no la pegues en el chat ni en el código.

### 2. Django en Render

1. Crea una cuenta en <https://render.com> con GitHub.
2. **New → Blueprint** y elige el repositorio. Render lee [render.yaml](../render.yaml).
3. Completa los valores que pide:

   | Variable | Valor |
   |---|---|
   | `DATABASE_URL` | La cadena de Neon |
   | `DJANGO_CSRF_ORIGENES` | Por ahora `https://pendiente.workers.dev`; se corrige en el paso 4 |
   | `INMOBILIARIA_NOMBRE`, `INMOBILIARIA_RUC`, `INMOBILIARIA_CUENTA` | Los datos que verá el inquilino |

4. Al terminar, Render muestra la URL del servicio, por ejemplo `https://rentaandes.onrender.com`. La construcción aplica las migraciones y carga los datos de demostración si la base está vacía.

La contraseña de `demo-admin` y `demo-inquilino` es `DEMO_PASSWORD`, en la pestaña **Environment** de Render.

### 3. Worker en Cloudflare

1. Crea una cuenta en <https://dash.cloudflare.com>.
2. En [cloudflare/wrangler.jsonc](../cloudflare/wrangler.jsonc), cambia `ORIGEN` por la URL de Render.
3. Desde la carpeta `cloudflare`, instala las herramientas e inicia sesión (abre el navegador):

   ```powershell
   npm install
   ```

   ```powershell
   npx wrangler login
   ```

4. Desde la carpeta principal, publica:

   ```powershell
   npm run publicar
   ```

   Muestra la URL pública: `https://rentaandes.TU-SUBDOMINIO.workers.dev`.

5. Desde la carpeta `cloudflare`, guarda el token de la tarea diaria. Pide el valor: pega el `TAREAS_TOKEN` de la pestaña **Environment** de Render.

   ```powershell
   npx wrangler secret put TAREAS_TOKEN
   ```

### 4. Unir las dos partes

En Render, cambia `DJANGO_CSRF_ORIGENES` por la URL de `workers.dev`, con `https://` y sin barra al final. Sin este paso, iniciar sesión da error 403.

### 5. Comprobar

- La URL de `workers.dev` muestra el inicio de sesión y deja entrar.
- `/admin/` se ve con estilos: los sirve Cloudflare.
- En Cloudflare, **Workers → rentaandes → Settings → Triggers** muestra el cron de las 11:00 UTC (06:00 en Perú).

## Qué hace Cloudflare

- **Dirección:** `rentaandes.juliosis.lat` (dominio propio: DNS y WAF de Cloudflare); `workers.dev` queda de respaldo. Se definen en `cloudflare/wrangler.jsonc`.
- **Seguridad:** fuerza HTTPS, corta rutas de ataque (`/.env`, `*.php`), agrega cabeceras y permite 15 intentos de ingreso por minuto y visitante.
- **Caché:** los estáticos se guardan una semana (`cloudflare/public/_headers`); las páginas con datos privados, nunca.
- **Cron:** tarea diaria a las 6:00 a. m. y una visita cada 10 minutos, de 7:00 a. m. a 11:50 p. m., para que Render no se duerma.
- **Turnstile:** programado pero apagado. Se enciende con la variable `TURNSTILE_CLAVE` y el secreto `TURNSTILE_SECRETO`.

## Límites del plan gratuito

- Render se duerme tras 15 minutos sin visitas y tarda cerca de un minuto en despertar. Ábrelo unos minutos antes de exponer.
- El disco de Render se borra en cada reinicio. Por eso los comprobantes se guardan en la base (`DOCUMENTOS_EN_BASE`).
- Neon gratuito tiene espacio limitado: cada comprobante ocupa hasta 5 MB.

## Problemas comunes

| Síntoma | Causa |
|---|---|
| Error 403 al iniciar sesión | `DJANGO_CSRF_ORIGENES` no coincide con la URL pública |
| «El sistema está iniciando» no termina | El servicio de Render falló: revisa sus registros |
| El Worker da error 1101 | `ORIGEN` sigue con el valor de ejemplo |
| El panel pierde estilos en `/admin/` | Cambió la versión de Django: vuelve a correr `npm run publicar` |
