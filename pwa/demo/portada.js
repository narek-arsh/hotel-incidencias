// Portada de la demo y barra superior. El huésped y el panel van en dos marcos
// con las páginas de siempre.
const $ = id => document.getElementById(id);
const estrecha = matchMedia("(max-width: 899px)");
let estado = { activa: false };
let vista = "ambos";
let rol = "mantenimiento";
let finEn = 0;
let ultimoAviso = 0;

async function pedir(ruta, metodo = "GET") {
  let r;
  try { r = await fetch(ruta, { method: metodo }); }
  catch { throw new Error(tr("No hay conexión. Inténtalo de nuevo.")); }
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(trError(d, "Algo ha fallado. Inténtalo de nuevo.")), { codigo: r.status });
  return d;
}

function anotar(nuevo) {
  estado = nuevo;
  if (!estado.activa) return;
  finEn = Date.now() + estado.quedan * 1000;
  localStorage.setItem("demo_invitacion", estado.invitacion);
}

function abrirMarco(id, ruta) { $(id).contentWindow.location.replace(ruta); }

// ── Portada ──────────────────────────────────────────────────
function mostrarPortada(aviso = "") {
  if (!$("demo").hidden) {
    abrirMarco("marco-huesped", "about:blank");
    abrirMarco("marco-personal", "about:blank");
  }
  $("demo").hidden = true;
  $("portada").hidden = false;
  $("aviso").textContent = aviso;
  $("aviso").hidden = !aviso;
  $("seguir").hidden = !(estado.activa && localStorage.getItem("demo_vista"));
}

async function volverAPortada() {
  try { anotar(await pedir("/demo/estado")); }
  catch (e) { mostrarPortada(e.message); return; }
  mostrarPortada(estado.caducada ? tr("Tu demo ha caducado. Puedes empezar otra.") : "");
}

async function empezarDeCero() {
  ["hotel_device_id", "hotel_nombre", "hotel_token", "hotel_user", "demo_vista", "demo_rol"]
    .forEach(k => localStorage.removeItem(k));
  anotar(await pedir(`/demo/nueva?idioma=${IDIOMA}`, "POST"));
}

async function conCuidado(tarea) {
  if (document.body.classList.contains("ocupado")) return;
  document.body.classList.add("ocupado");
  try { await tarea(); }
  catch (e) {
    if (e.codigo === 401) await volverAPortada();
    else mostrarPortada(e.message);
  } finally { document.body.classList.remove("ocupado"); }
}

// ── Dentro ───────────────────────────────────────────────────
async function abrirPersonal() {
  const d = await pedir(`/demo/perfil/${rol}`, "POST");
  localStorage.setItem("hotel_token", d.access_token);
  localStorage.setItem("hotel_user", JSON.stringify(d.usuario));
  abrirMarco("marco-personal", "/panel");
}

function verVista(nueva) {
  vista = nueva;
  localStorage.setItem("demo_vista", vista);
  localStorage.setItem("demo_rol", rol);
  const real = vista === "ambos" && estrecha.matches ? "huesped" : vista;  // en el móvil no caben los dos
  $("demo").dataset.vista = real;
  document.querySelectorAll("[data-ver]").forEach(b => b.setAttribute("aria-pressed", b.dataset.ver === real));
  $("rol").value = rol;
}

async function entrar(nuevaVista, nuevoRol) {
  if (!estado.activa) await empezarDeCero();
  rol = nuevoRol || rol;
  $("portada").hidden = true;
  $("demo").hidden = false;
  verVista(nuevaVista);
  pintarTiempo();
  await abrirPersonal();
  abrirMarco("marco-huesped", `/h/${estado.huesped}`);
}

document.querySelectorAll(".op[data-vista]").forEach(b =>
  b.addEventListener("click", () => conCuidado(() => entrar(b.dataset.vista, b.dataset.rol))));
$("btn-continuar").addEventListener("click", () => conCuidado(() =>
  entrar(localStorage.getItem("demo_vista"), localStorage.getItem("demo_rol"))));
$("btn-cero").addEventListener("click", () => conCuidado(async () => { await empezarDeCero(); mostrarPortada(); }));
document.querySelectorAll("[data-ver]").forEach(b => b.addEventListener("click", () => verVista(b.dataset.ver)));
$("rol").addEventListener("change", e => conCuidado(async () => {
  rol = e.target.value;
  verVista(vista);
  await abrirPersonal();
}));
$("btn-salir").addEventListener("click", volverAPortada);
estrecha.addEventListener("change", () => verVista(vista));
addEventListener("message", e => {
  if (e.origin === location.origin && e.data === "demo:salir") volverAPortada();
});

// ── Idioma ───────────────────────────────────────────────────
document.querySelectorAll("[data-idioma-boton]").forEach(b => b.addEventListener("click", () => {
  IDIOMA = b.dataset.idiomaBoton;
  guardarIdioma(IDIOMA);
  traducirPagina();
  volverAPortada();
}));
// Cambiado desde el perfil del panel, que va en su propio marco
addEventListener("storage", e => {
  if (e.key !== "hotel_idioma") return;
  IDIOMA = idiomaInicial();
  traducirPagina();
  pintarTiempo();
});

// ── Tiempo restante ──────────────────────────────────────────
function pintarTiempo() {
  const s = Math.max(0, Math.ceil((finEn - Date.now()) / 1000));
  $("tiempo").textContent = tr("Se borra en {tiempo} sin uso", { tiempo: `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}` });
  $("tiempo").classList.toggle("poco", s < 300);
  return s;
}

// Tocar la demo renueva el tiempo. Como mucho se avisa al servidor cada 30 segundos.
async function hayActividad() {
  if ($("demo").hidden || Date.now() - ultimoAviso < 30000) return;
  ultimoAviso = Date.now();
  try { anotar(await pedir("/demo/sigo", "POST")); }
  catch (e) { if (e.codigo === 401) volverAPortada(); }
}

for (const id of ["marco-huesped", "marco-personal"]) {
  $(id).addEventListener("load", e => {
    for (const tipo of ["pointerdown", "keydown"])
      e.target.contentWindow.addEventListener(tipo, hayActividad, { passive: true });
  });
}

let comprobando = false;
setInterval(async () => {
  if ($("demo").hidden || pintarTiempo() > 0 || comprobando) return;
  comprobando = true;
  try {
    anotar(await pedir("/demo/estado"));  // quizá la ha renovado otra pestaña
    if (!estado.activa) mostrarPortada(tr("Tu demo ha caducado. Puedes empezar otra."));
  } catch {}
  comprobando = false;
}, 1000);

recogerTextos();
traducirPagina();
volverAPortada();
