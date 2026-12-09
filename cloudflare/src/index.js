/**
 * Entrada pública de RentaAndes en Cloudflare Workers.
 *
 * - fetch: recibe a los visitantes en workers.dev y pasa la solicitud a Django (Render).
 *   Los archivos estáticos no llegan aquí: los sirve Cloudflare desde ./public.
 * - scheduled: llama una vez por día a la tarea de cuotas y estados (ADR-003).
 */

const RUTA_TAREAS = "/api/tareas/";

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

function paginaDeEspera() {
  const html = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="10">
<title>RentaAndes</title></head>
<body style="font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;background:#f8f9ff">
<main style="text-align:center;padding:24px"><h1 style="font-size:24px">El sistema está iniciando</h1>
<p>Tarda cerca de un minuto. Esta página se recarga sola.</p></main></body></html>`;
  return new Response(html, {
    status: 503,
    headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Retry-After": "10" },
  });
}

async function atender(solicitud, env) {
  const url = new URL(solicitud.url);
  // La tarea diaria solo la llama el cron de este Worker, directo a Django.
  if (url.pathname.startsWith(RUTA_TAREAS)) return new Response("No encontrado", { status: 404 });

  const destino = enOrigen(url, env);
  let respuesta;
  try {
    respuesta = await fetch(new Request(destino, solicitud), { redirect: "manual" });
  } catch (error) {
    console.error("Django no responde:", error.message);
    return paginaDeEspera();
  }

  // Una redirección absoluta al dominio de Render sacaría al visitante de Cloudflare.
  const ubicacion = respuesta.headers.get("Location");
  if (ubicacion) {
    const salto = new URL(ubicacion, destino);
    if (salto.host === destino.host) {
      respuesta = new Response(respuesta.body, respuesta);
      respuesta.headers.set("Location", salto.pathname + salto.search + salto.hash);
    }
  }
  return respuesta;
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
  scheduled: (evento, env) => tareaDiaria(env),
};
