/**
 * Entrada pública de RentaAndes en Cloudflare Workers.
 *
 * - fetch: recibe a los visitantes en workers.dev y pasa la solicitud a Django (Render).
 *   Los archivos estáticos no llegan aquí: los sirve Cloudflare desde ./public.
 * - Antes de llegar a Django: fuerza HTTPS, corta rutas de ataque, limita los intentos de
 *   ingreso y comprueba Turnstile (contra robots). Después agrega cabeceras de seguridad.
 * - scheduled: llama una vez por día a la tarea de cuotas y estados (ADR-003) y, en horario
 *   de uso, visita a Render para que no se duerma.
 */

const RUTA_TAREAS = "/api/tareas/";
const RUTA_INGRESO = "/cuenta/ingresar/";
const RUTAS_CON_CLAVE = [RUTA_INGRESO, "/admin/login/"];
const CRON_DESPIERTO = "*/10"; // ver "triggers" en wrangler.jsonc
// Rutas que solo piden los robots que buscan fallas: este sistema no las tiene.
const RUTA_DE_ATAQUE = /^\/(\.env|\.git|\.aws|wp-|wordpress|phpmyadmin|xmlrpc|cgi-bin)|\.(php|asp|aspx|jsp)$/i;
const CABECERAS_SEGURAS = {
  "Strict-Transport-Security": "max-age=2592000",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "same-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
  "Content-Security-Policy": "frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'",
};

function origen(env) {
  if (!env.ORIGEN || env.ORIGEN.includes("CAMBIAR")) {
    throw new Error("Falta configurar ORIGEN en wrangler.jsonc con la URL de Render.");
  }
  return new URL(env.ORIGEN);
}

/** Misma ruta y consulta, pero en el servidor de Django. */
function enOrigen(url, env) {
  const destino = new URL(url);
  const { protocol, host } = origen(env);
  destino.protocol = protocol;
  destino.host = host;
  return destino;
}

function pagina(estado, titulo, texto, { cabeceras = {}, recargar = false } = {}) {
  const html = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">${recargar ? '<meta http-equiv="refresh" content="10">' : ""}
<title>RentaAndes</title></head>
<body style="font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;background:#f8f9ff">
<main style="text-align:center;padding:24px"><h1 style="font-size:24px">${titulo}</h1>
<p>${texto}</p></main></body></html>`;
  return new Response(html, {
    status: estado,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", ...cabeceras },
  });
}

const VOLVER = `<a href="${RUTA_INGRESO}">Volver a intentar</a>`;
const paginaDeEspera = () =>
  pagina(503, "El sistema está iniciando", "Tarda cerca de un minuto. Esta página se recarga sola.", {
    cabeceras: { "Retry-After": "10" },
    recargar: true,
  });

/** Máximo de intentos de ingreso por visitante; si el límite no está disponible, deja pasar. */
async function demasiadosIntentos(solicitud, env) {
  if (!env.LIMITE_INGRESO) return false;
  try {
    const { success } = await env.LIMITE_INGRESO.limit({ key: solicitud.headers.get("CF-Connecting-IP") ?? "sin-ip" });
    return !success;
  } catch (error) {
    console.error("Límite de ingreso no disponible:", error.message);
    return false;
  }
}

const turnstileActivo = (env) => Boolean(env.TURNSTILE_CLAVE && env.TURNSTILE_SECRETO);

/** Pregunta a Cloudflare si el formulario lo envió una persona. Si Turnstile no responde, deja pasar. */
async function esUnaPersona(solicitud, env) {
  let token = "";
  try {
    token = (await solicitud.clone().formData()).get("cf-turnstile-response") ?? "";
  } catch {
    return false; // no es un formulario
  }
  if (!token) return false;
  try {
    const respuesta = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
      method: "POST",
      body: new URLSearchParams({ secret: env.TURNSTILE_SECRETO, response: token }),
    });
    return (await respuesta.json()).success === true;
  } catch (error) {
    console.error("Turnstile no responde:", error.message);
    return true;
  }
}

/** Agrega la casilla de Turnstile al formulario de ingreso, sin tocar Django. */
function conTurnstile(respuesta, env) {
  const casilla = `<div class="cf-turnstile" data-sitekey="${env.TURNSTILE_CLAVE}" data-size="flexible" data-language="es" data-theme="light"></div>`;
  return new HTMLRewriter()
    .on("head", {
      element: (e) => e.append('<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>', { html: true }),
    })
    .on(`form[action="${RUTA_INGRESO}"] button[type="submit"]`, { element: (e) => e.before(casilla, { html: true }) })
    .transform(respuesta);
}

/** Cabeceras para Django: si el formulario salió de esta misma página, que lo vea como propio (CSRF). */
function cabecerasPara(solicitud, url, destino) {
  const cabeceras = new Headers(solicitud.headers);
  if (cabeceras.get("Origin") === url.origin) cabeceras.set("Origin", destino.origin);
  const referencia = cabeceras.get("Referer");
  if (referencia?.startsWith(url.origin + "/")) cabeceras.set("Referer", destino.origin + referencia.slice(url.origin.length));
  return cabeceras;
}

async function atender(solicitud, env) {
  const url = new URL(solicitud.url);
  if (url.protocol === "http:" && url.hostname !== "localhost" && url.hostname !== "127.0.0.1") {
    url.protocol = "https:";
    return Response.redirect(url.href, 301);
  }
  if (RUTA_DE_ATAQUE.test(url.pathname)) return new Response("Prohibido", { status: 403 });
  // La tarea diaria solo la llama el cron de este Worker, directo a Django.
  if (url.pathname.startsWith(RUTA_TAREAS)) return new Response("No encontrado", { status: 404 });

  const destino = enOrigen(url, env);
  if (solicitud.method === "POST" && RUTAS_CON_CLAVE.includes(url.pathname)) {
    if (await demasiadosIntentos(solicitud, env)) {
      return pagina(429, "Demasiados intentos", `Espera un minuto. ${VOLVER}`, { cabeceras: { "Retry-After": "60" } });
    }
    if (url.pathname === RUTA_INGRESO && turnstileActivo(env) && !(await esUnaPersona(solicitud, env))) {
      return pagina(403, "No pudimos comprobar que eres una persona", `Marca la casilla antes de ingresar. ${VOLVER}`);
    }
  }

  let respuesta;
  try {
    const haciaDjango = new Request(new Request(destino, solicitud), { headers: cabecerasPara(solicitud, url, destino) });
    respuesta = await fetch(haciaDjango, { redirect: "manual" });
  } catch (error) {
    console.error("Django no responde:", error.message);
    return paginaDeEspera();
  }

  respuesta = new Response(respuesta.body, respuesta);
  for (const [nombre, valor] of Object.entries(CABECERAS_SEGURAS)) respuesta.headers.set(nombre, valor);

  // Una redirección absoluta al dominio de Render sacaría al visitante de Cloudflare.
  const ubicacion = respuesta.headers.get("Location");
  if (ubicacion) {
    const salto = new URL(ubicacion, destino);
    if (salto.host === destino.host) {
      respuesta.headers.set("Location", salto.pathname + salto.search + salto.hash);
    }
  }
  const esIngreso = url.pathname === RUTA_INGRESO && respuesta.headers.get("Content-Type")?.startsWith("text/html");
  return esIngreso && turnstileActivo(env) ? conTurnstile(respuesta, env) : respuesta;
}

/** Render gratuito se duerme a los 15 minutos: una visita corta lo mantiene despierto. */
async function mantenerDespierto(env) {
  const respuesta = await fetch(new URL(RUTA_INGRESO, origen(env)));
  console.log("Render despierto:", respuesta.status);
}

async function tareaDiaria(env) {
  const respuesta = await fetch(new URL("/api/tareas/diarias/", origen(env)), {
    method: "POST",
    headers: { Authorization: `Bearer ${env.TAREAS_TOKEN}` },
  });
  const cuerpo = await respuesta.text();
  // El error hace que Cloudflare marque la ejecución como fallida y quede en el registro.
  if (!respuesta.ok) throw new Error(`La tarea diaria respondió ${respuesta.status}: ${cuerpo.slice(0, 200)}`);
  console.log("Tarea diaria:", cuerpo);
}

export default {
  fetch: atender,
  scheduled: (evento, env) => (evento.cron?.startsWith(CRON_DESPIERTO) ? mantenerDespierto(env) : tareaDiaria(env)),
};
