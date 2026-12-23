// ── Mis avisos ────────────────────────────────────────────────
async function cargarMis() {
  const l = document.getElementById("mis-lista");
  avisoEnLista(l, "loading", tr("Cargando..."));
  try {
    const r = await fetch(`${API}/api/incidencias/`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    let data = await r.json();
    // Gobernanta ve todas desde la API; aquí filtramos solo lo que ella misma reportó
    if (usuario.rol === "gobernanta") {
      data = data.filter(i => i.reporter && i.reporter.id === usuario.id);
    }
    cache = data;
    if (usuario.rol === "limpiadora") {
      // "Mis tareas" = todo lo que no está resuelto todavía: lo asignado a ella y lo que ella misma reportó
      const asignadas = data.filter(i => i.asignado && i.asignado.id === usuario.id && i.estado !== "resuelto");
      const propias = data.filter(i => i.reporter && i.reporter.id === usuario.id && i.estado !== "resuelto");
      let html = "";
      if (asignadas.length) {
        html += `<span class="section-label">${tr("Asignadas a ti")}</span>` + asignadas.map(i => cardHtml(i, true, false)).join("");
      }
      if (propias.length) {
        html += `<span class="section-label" style="margin-top:${asignadas.length ? '18px' : '0'}">${tr("Tus avisos pendientes")}</span>` + propias.map(i => cardHtml(i, true, false)).join("");
      }
      l.innerHTML = html || `<div class="empty">${tr("No tienes tareas pendientes ahora mismo.")}</div>`;
    } else {
      l.innerHTML = data.length ? data.map(i => cardHtml(i, true, false)).join("") : `<div class="empty">${tr("No has enviado ningún aviso todavía.")}</div>`;
    }
  } catch { avisoEnLista(l, "empty", tr("Error de conexión.")); }
}

async function cargarHistorico() {
  const l = document.getElementById("historico-lista");
  avisoEnLista(l, "loading", tr("Cargando..."));
  try {
    const r = await fetch(`${API}/api/incidencias/`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    const data = await r.json();
    cache = data;
    const finalizadas = data.filter(i => i.asignado && i.asignado.id === usuario.id && i.estado === "resuelto");
    const reportes = data.filter(i => i.reporter && i.reporter.id === usuario.id && i.estado === "resuelto");
    let html = "";
    if (finalizadas.length) {
      html += `<span class="section-label">${tr("Trabajos finalizados")}</span>` + finalizadas.map(i => cardHtml(i, true, false)).join("");
    }
    if (reportes.length) {
      html += `<span class="section-label" style="margin-top:${finalizadas.length ? '18px' : '0'}">${tr("Tus reportes resueltos")}</span>` + reportes.map(i => cardHtml(i, true, false)).join("");
    }
    l.innerHTML = html || `<div class="empty">${tr("Todavía no hay nada en tu histórico.")}</div>`;
  } catch { avisoEnLista(l, "empty", tr("Error de conexión.")); }
}

