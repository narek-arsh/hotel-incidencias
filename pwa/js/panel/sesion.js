// ── Init ──────────────────────────────────────────────────────
window.addEventListener("load", () => {
  if ("serviceWorker" in navigator && !window.MODO_DEMO) navigator.serviceWorker.register("/sw.js");
  if (token && usuario) showApp();
});

// ── Login ─────────────────────────────────────────────────────
async function doLogin() {
  const user = document.getElementById("login-user").value.trim();
  const pass = document.getElementById("login-pass").value;
  const err = document.getElementById("login-err");
  const btn = document.getElementById("login-btn");
  err.style.display = "none";
  btn.disabled = true; btn.textContent = tr("Accediendo...");
  try {
    const fd = new URLSearchParams();
    fd.append("username", user); fd.append("password", pass);
    const r = await fetch(`${API}/api/auth/login`, { method: "POST", headers: {"Content-Type":"application/x-www-form-urlencoded"}, body: fd });
    const d = await r.json();
    if (!r.ok) { err.textContent = trError(d); err.style.display = "block"; return; }
    token = d.access_token; usuario = d.usuario;
    localStorage.setItem("hotel_token", token);
    localStorage.setItem("hotel_user", JSON.stringify(usuario));
    showApp();
  } catch { err.textContent = tr("Error de conexión"); err.style.display = "block"; }
  finally { btn.disabled = false; btn.textContent = tr("Acceder"); }
}
document.getElementById("login-pass").addEventListener("keydown", e => { if (e.key === "Enter") doLogin(); });
document.getElementById("login-user").addEventListener("keydown", e => { if (e.key === "Enter") document.getElementById("login-pass").focus(); });

function showApp() {
  if (!usuario) { showScreen("login"); return; }
  const rol = usuario.rol;

  if (rol === "limpiadora") {
    document.getElementById("limp-sub").textContent = usuario.nombre + (usuario.planta ? " · " + usuario.planta : "");
    document.getElementById("nav-mis").lastChild.textContent = tr("Mis tareas");
    document.getElementById("nav-nueva").lastChild.textContent = tr("Abrir incidencia");
    document.getElementById("nav-historico").style.display = "flex";
    showScreen("limpiadora");
    cargarHabitacionesParaForm();
    showTab("mis");
  } else if (rol === "gobernanta") {
    // Gobernanta reporta como limpiadora y además ve todas las incidencias (solo lectura) en su propia pestaña
    document.getElementById("limp-sub").textContent = usuario.nombre + " · " + tr("Gobernanta");
    document.getElementById("nav-todas-gob").style.display = "flex";
    showScreen("limpiadora");
    cargarHabitacionesParaForm();
    showTab("todas-gob");
  } else if (rol === "mantenimiento" || rol === "admin") {
    document.getElementById("mant-sub").textContent = usuario.nombre + (rol === "admin" ? " · Admin" : "");
    document.getElementById("nav-usuarios").style.display = rol === "admin" ? "flex" : "none";
    document.getElementById("nav-habitaciones").style.display = rol === "admin" ? "flex" : "none";
    showScreen("mantenimiento");
    buildFiltros();
    cargarTodas();
  } else {
    showScreen("login");
    const e = document.getElementById("login-err");
    e.textContent = tr("Usuario no autorizado.");
    e.style.display = "block";
    return;
  }
  iniciarTiempoReal();
}

// Se recarga para volver a pintar la pantalla entera; la sesión sigue abierta
function cambiarIdioma(idioma) { guardarIdioma(idioma); location.reload(); }

function showScreen(n) {
  document.querySelectorAll(".screen").forEach(s => s.classList.remove("active"));
  document.getElementById("screen-" + n).classList.add("active");
}
function logout() { localStorage.removeItem("hotel_token"); localStorage.removeItem("hotel_user"); token = null; usuario = null; location.reload(); }

