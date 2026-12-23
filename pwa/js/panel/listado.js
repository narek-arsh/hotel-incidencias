// ── Todas (mantenimiento/admin/gobernanta-lectura) ─────────────
let soloLecturaGobernanta = false;

function buildFiltros() {
  const opts = [["todos",tr("Todos")],["recibido",tr("Recibidos")],["asignado",tr("Asignados")],["en_curso",tr("En curso")],["esperando_material",tr("Esperando")]];
  document.getElementById("filtros").innerHTML = opts.map(([k,l]) => `<span class="chip ${k===filtroSel?'sel':''}" onclick="setFiltro('${k}')">${l}</span>`).join("");
}
function setFiltro(f) { filtroSel = f; buildFiltros(); renderTodas(); }

async function cargarTodas(soloLectura) {
  if (soloLectura !== undefined) soloLecturaGobernanta = soloLectura;
  try {
    const r = await fetch(`${API}/api/incidencias/`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    cache = await r.json();
    if (usuario.rol === "admin") poblarFiltroUsuario();
    renderTodas();
  } catch {}
}

function poblarFiltroUsuario() {
  const wrap = document.getElementById("filtro-usuario-wrap");
  const sel = document.getElementById("filtro-usuario");
  wrap.style.display = "block";
  const reporters = {};
  cache.forEach(i => { if (i.reporter) reporters[i.reporter.id] = i.reporter.nombre; });
  const valorActual = sel.value;
  sel.innerHTML = `<option value="">${tr("Todos los usuarios")}</option>` +
    Object.entries(reporters).map(([id,nombre]) => `<option value="${id}">${esc(nombre)}</option>`).join("");
  sel.value = valorActual;
}

function renderTodas() {
  const l = document.getElementById("todas-lista");
  let incs = cache.filter(i => i.estado !== "resuelto");
  if (filtroSel !== "todos") incs = incs.filter(i => i.estado === filtroSel);
  const filtroUsuarioSel = usuario.rol === "admin" ? document.getElementById("filtro-usuario").value : "";
  if (filtroUsuarioSel) incs = incs.filter(i => i.reporter && String(i.reporter.id) === filtroUsuarioSel);
  l.innerHTML = incs.length ? incs.map(i => cardHtml(i, true, !soloLecturaGobernanta)).join("") : `<div class="empty">${tr("Sin incidencias en esta categoría.")}</div>`;
}

async function cargarResueltas() {
  const l = document.getElementById("resueltas-lista");
  avisoEnLista(l, "loading", tr("Cargando..."));
  try {
    const r = await fetch(`${API}/api/incidencias/`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    cache = await r.json();
    const resueltas = cache.filter(i => i.estado === "resuelto");
    l.innerHTML = resueltas.length ? resueltas.map(i => cardHtml(i, true, !soloLecturaGobernanta)).join("") : `<div class="empty">${tr("No hay incidencias resueltas todavía.")}</div>`;
  } catch { avisoEnLista(l, "empty", tr("Error de conexión.")); }
}

