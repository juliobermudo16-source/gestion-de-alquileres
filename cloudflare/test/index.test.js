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
