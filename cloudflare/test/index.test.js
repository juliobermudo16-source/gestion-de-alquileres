import assert from "node:assert/strict";
import { afterEach, test } from "node:test";

import worker from "../src/index.js";

const ENV = { ORIGEN: "https://alquileres.onrender.com", TAREAS_TOKEN: "token-de-prueba" };
const fetchReal = globalThis.fetch;
let llamadas = [];

function simular(responder) {
  llamadas = [];
  globalThis.fetch = async (entrada, opciones) => {
    const solicitud = entrada instanceof Request ? entrada : new Request(entrada, opciones);
    llamadas.push({ solicitud, opciones });
    return responder(solicitud);
  };
}
const visitar = (ruta, opciones) => worker.fetch(new Request(`https://rentaandes.ejemplo.workers.dev${ruta}`, opciones), ENV);

afterEach(() => { globalThis.fetch = fetchReal; });

test("pasa la ruta, la consulta, el método y las cookies a Django", async () => {
  simular(() => new Response("hola"));
  const respuesta = await visitar("/panel/cuotas/?mes=3", { method: "POST", body: "a=1", headers: { Cookie: "sessionid=x" } });
  const { solicitud, opciones } = llamadas[0];
  assert.equal(solicitud.url, "https://alquileres.onrender.com/panel/cuotas/?mes=3");
  assert.equal(solicitud.method, "POST");
  assert.equal(await solicitud.text(), "a=1");
  assert.equal(opciones.redirect, "manual");
  assert.equal(await respuesta.text(), "hola");
});

test("una ruta con doble barra no lleva a otro servidor", async () => {
  simular(() => new Response("hola"));
  await visitar("//malo.example/robo");
  assert.equal(new URL(llamadas[0].solicitud.url).host, "alquileres.onrender.com");
});

test("las redirecciones a Render se quedan en Cloudflare", async () => {
  simular(() => new Response(null, {
    status: 302,
    headers: [["Location", "https://alquileres.onrender.com/panel/?a=1"], ["Set-Cookie", "uno=1"], ["Set-Cookie", "dos=2"]],
  }));
  const respuesta = await visitar("/");
  assert.equal(respuesta.status, 302);
  assert.equal(respuesta.headers.get("Location"), "/panel/?a=1");
  assert.deepEqual(respuesta.headers.getSetCookie(), ["uno=1", "dos=2"]);
});

test("una redirección externa no se toca", async () => {
  simular(() => new Response(null, { status: 302, headers: { Location: "https://otro.example/x" } }));
  assert.equal((await visitar("/")).headers.get("Location"), "https://otro.example/x");
});

test("la tarea diaria no se puede llamar desde internet", async () => {
  simular(() => new Response("hola"));
  assert.equal((await visitar("/api/tareas/diarias/", { method: "POST" })).status, 404);
  assert.equal(llamadas.length, 0);
});

test("si Django no responde muestra la página de espera", async () => {
  simular(() => { throw new Error("sin conexión"); });
  const respuesta = await visitar("/panel/");
  assert.equal(respuesta.status, 503);
  assert.match(await respuesta.text(), /está iniciando/);
});

test("el cron llama a la tarea con el token", async () => {
  simular(() => Response.json({ ok: true }));
  await worker.scheduled({}, ENV);
  const { solicitud } = llamadas[0];
  assert.equal(solicitud.url, "https://alquileres.onrender.com/api/tareas/diarias/");
  assert.equal(solicitud.method, "POST");
  assert.equal(solicitud.headers.get("Authorization"), "Bearer token-de-prueba");
});

test("el cron falla de forma visible si Django rechaza la tarea", async () => {
  simular(() => new Response("no autorizado", { status: 401 }));
  await assert.rejects(worker.scheduled({}, ENV), /401/);
});

test("sin ORIGEN configurado avisa en vez de visitar un sitio ajeno", async () => {
  simular(() => new Response("hola"));
  await assert.rejects(worker.fetch(new Request("https://x.workers.dev/"), { ORIGEN: "https://CAMBIAR.onrender.com" }), /ORIGEN/);
  assert.equal(llamadas.length, 0);
});

test("http pasa a https", async () => {
  const respuesta = await worker.fetch(new Request("http://rentaandes.ejemplo.workers.dev/panel/?a=1"), ENV);
  assert.equal(respuesta.status, 301);
  assert.equal(respuesta.headers.get("Location"), "https://rentaandes.ejemplo.workers.dev/panel/?a=1");
});

test("las rutas de ataque se cortan sin molestar a Django", async () => {
  simular(() => new Response("hola"));
  for (const ruta of ["/.env", "/.git/config", "/wp-login.php", "/admin/x.php"]) assert.equal((await visitar(ruta)).status, 403);
  assert.equal(llamadas.length, 0);
});

test("agrega las cabeceras de seguridad", async () => {
  simular(() => new Response("hola"));
  const { headers } = await visitar("/panel/");
  assert.equal(headers.get("X-Content-Type-Options"), "nosniff");
  assert.match(headers.get("Content-Security-Policy"), /frame-ancestors 'none'/);
});

test("un formulario propio llega a Django como propio; uno ajeno no", async () => {
  simular(() => new Response("hola"));
  const propio = "https://rentaandes.ejemplo.workers.dev";
  await visitar("/portal/", { method: "POST", body: "a=1", headers: { Origin: propio, Referer: propio + "/portal/" } });
  await visitar("/portal/", { method: "POST", body: "a=1", headers: { Origin: "https://malo.example", Referer: propio + ".malo.example/" } });
  assert.equal(llamadas[0].solicitud.headers.get("Origin"), "https://alquileres.onrender.com");
  assert.equal(llamadas[0].solicitud.headers.get("Referer"), "https://alquileres.onrender.com/portal/");
  assert.equal(llamadas[1].solicitud.headers.get("Origin"), "https://malo.example");
  assert.equal(llamadas[1].solicitud.headers.get("Referer"), propio + ".malo.example/");
});

const ingresar = (cuerpo, env, ruta = "/cuenta/ingresar/") =>
  worker.fetch(new Request(`https://x.workers.dev${ruta}`, { method: "POST", body: new URLSearchParams(cuerpo) }), { ...ENV, ...env });

test("limita los intentos de ingreso", async () => {
  simular(() => new Response("hola"));
  const LIMITE_INGRESO = { limit: async () => ({ success: false }) };
  assert.equal((await ingresar({ a: "1" }, { LIMITE_INGRESO })).status, 429);
  assert.equal((await ingresar({ a: "1" }, { LIMITE_INGRESO }, "/admin/login/")).status, 429);
  assert.equal((await ingresar({ a: "1" }, { LIMITE_INGRESO }, "/portal/")).status, 200);
});

test("si el límite falla, se puede ingresar igual", async () => {
  simular(() => new Response("hola"));
  const LIMITE_INGRESO = { limit: async () => { throw new Error("caído"); } };
  assert.equal((await ingresar({ a: "1" }, { LIMITE_INGRESO })).status, 200);
});

const TURNSTILE = { TURNSTILE_CLAVE: "publica", TURNSTILE_SECRETO: "secreta" };
const conVerificacion = (resultado) => simular((s) => (s.url.includes("siteverify") ? resultado() : new Response("hola")));

test("Turnstile: sin marcar la casilla no se ingresa", async () => {
  conVerificacion(() => Response.json({ success: true }));
  assert.equal((await ingresar({ username: "a" }, TURNSTILE)).status, 403);
  assert.equal(llamadas.length, 0);
});

test("Turnstile: un robot no ingresa y una persona sí", async () => {
  conVerificacion(() => Response.json({ success: false }));
  assert.equal((await ingresar({ "cf-turnstile-response": "t" }, TURNSTILE)).status, 403);
  conVerificacion(() => Response.json({ success: true }));
  assert.equal((await ingresar({ username: "a", "cf-turnstile-response": "t" }, TURNSTILE)).status, 200);
  assert.match(await llamadas[0].solicitud.text(), /secret=secreta&response=t/);
  assert.match(await llamadas[1].solicitud.text(), /username=a/);
});

test("Turnstile: si Cloudflare no responde, se puede ingresar igual", async () => {
  conVerificacion(() => { throw new Error("caído"); });
  assert.equal((await ingresar({ "cf-turnstile-response": "t" }, TURNSTILE)).status, 200);
});

test("el cron corto solo despierta a Render", async () => {
  simular(() => new Response("hola"));
  await worker.scheduled({ cron: "*/10 0-4,12-23 * * *" }, ENV);
  assert.equal(llamadas[0].solicitud.url, "https://alquileres.onrender.com/cuenta/ingresar/");
  assert.equal(llamadas[0].solicitud.method, "GET");
});
