// Al añadir un .js o .css hay que apuntarlo aquí (lo comprueba tests/test_web.py)
const CACHE = "hotel-v5";
const ASSETS = [
  "/",
  "/manifest.json",
  "/static/css/panel.css",
  "/static/js/comun.js",
  "/static/js/acciones.js",
  "/static/js/textos.js",
  "/static/js/idioma.js",
  "/static/js/panel/estado.js",
  "/static/js/panel/sesion.js",
  "/static/js/panel/navegacion.js",
  "/static/js/panel/formulario.js",
  "/static/js/panel/avisos.js",
  "/static/js/panel/gobernanta.js",
  "/static/js/panel/listado.js",
  "/static/js/panel/tarjeta.js",
  "/static/js/panel/detalle.js",
  "/static/js/panel/password.js",
  "/static/js/panel/usuarios.js",
  "/static/js/panel/habitaciones.js",
  "/static/js/panel/traduccion.js",
  "/static/js/panel/ventanas.js",
  "/static/js/panel/notificaciones.js",
  "/static/js/panel/tiempo_real.js",
  "/static/css/huesped.css",
  "/static/js/huesped/estado.js",
  "/static/js/huesped/textos.js",
  "/static/js/huesped/fotos.js",
  "/static/js/huesped/perfil.js",
  "/static/js/huesped/solicitudes.js",
  "/static/js/huesped/idioma.js",
  "/static/js/huesped/pasos.js",
  "/static/js/huesped/envio.js",
  "/static/js/huesped/inicio.js",
];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)));
  self.skipWaiting();
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys =>
    Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))
  ));
  self.clients.claim();
});

self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  if (e.request.url.includes("/api/")) return; // No cachear API
  e.respondWith(
    fetch(e.request).catch(() => caches.match(e.request))
  );
});
