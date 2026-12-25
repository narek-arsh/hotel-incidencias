// ── Card ──────────────────────────────────────────────────────
function puedeGestionarJS(inc) {
  const rol = usuario.rol;
  if (rol === "admin") return true;
  if (rol === "mantenimiento") return inc.tipo_solicitud !== "limpieza";
  if (rol === "gobernanta") return inc.tipo_solicitud === "limpieza";
  if (rol === "limpiadora") return inc.asignado && inc.asignado.id === usuario.id;
  return false;
}

function puedeComentarJS(inc) {
  if (puedeGestionarJS(inc)) return true;
  if (usuario.rol === "gobernanta" && inc.reporter && inc.reporter.id === usuario.id) return true;
  return false;
}

// Mensaje en lugar de la lista. Si ya hay tarjetas no las quita: un refresco no
// debe hacer parpadear la pantalla ni vaciarla porque falle la conexión un momento.
function avisoEnLista(lista, clase, texto) {
  if (!lista.querySelector(".card")) lista.innerHTML = `<div class="${clase}">${texto}</div>`;
}

function cardHtml(inc, withAction = false, mantView = false) {
  const bc = {recibido:"var(--slate)",asignado:"#3D5A99",en_curso:"var(--gold)",esperando_material:"#4A5A72",resuelto:"var(--emerald)"}[inc.estado]||"var(--slate)";
  const esHuesped = inc.origen === "huesped";
  const esLimpieza = inc.tipo_solicitud === "limpieza";
  const tipo = esLimpieza
    ? (TIPOS_LIMPIEZA[inc.tipo_limpieza] || tr("🧹 Solicitud de limpieza"))
    : inc.tipo === "otro" ? (inc.descripcion||tr("Otro")) : (TIPOS[inc.tipo]||inc.tipo);
  const autor = esHuesped
    ? (inc.nombre_huesped ? tr("Huésped: {nombre}", {nombre: inc.nombre_huesped}) : tr("Huésped"))
    : (inc.reporter?.nombre || "");
  const fecha = parseUTC(inc.creado_en);
  const diff = Math.floor((Date.now()-fecha)/60000);
  const ft = diff < 60 ? tr("hace {n}m", {n: diff}) : diff < 1440 ? tr("hace {n}h", {n: Math.floor(diff/60)}) : fecha.toLocaleDateString(LOCALES[IDIOMA]);
  const fotos = (inc.fotos||[]).map(f=>`<img src="${esc(f.url)}" data-click="openFotoViewer" data-args="$src" style="width:44px;height:44px;object-fit:cover;border-radius:3px;border:1px solid var(--border);cursor:pointer">`).join("");
  const gestionable = mantView ? true : puedeGestionarJS(inc);
  const btnLabel = gestionable ? tr("Gestionar") : tr("Ver detalle");
  const btnFn = mantView ? "abrirDetalle" : "verDetalleLimpiadora";
  const btn = withAction ? `<button type="button" data-click="${btnFn}" data-args="${inc.id}" style="margin-top:10px;width:100%;padding:8px;border:1px solid var(--border);border-radius:var(--r);background:var(--slate-bg);font-size:11px;font-weight:600;color:var(--ink);cursor:pointer">${btnLabel}</button>` : "";
  const huespedBadge = esHuesped ? `<span style="font-size:10px;font-weight:700;padding:2px 7px;border-radius:2px;background:#EDE4F7;color:#6B3FA0;text-transform:uppercase">${tr("Huésped")}</span>` : "";
  const asignadoTxt = inc.asignado ? `<div style="font-size:11px;color:var(--slate);margin-top:2px">→ ${esc(inc.asignado.nombre)}</div>` : "";
  return `<div class="card" style="border-left:3px solid ${bc}">
    <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:8px">
      <div>
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:4px">
          <span class="card-room">${esc(tr("Hab. {n}", {n: inc.habitacion}))}</span>
          ${huespedBadge}
          <span class="badge badge-${inc.prioridad}">${tr(inc.prioridad)}</span>
          <span class="badge badge-${inc.estado}">${ESTADOS[inc.estado]||inc.estado}</span>
        </div>
        <div class="card-type">${esc(tipo)}</div>
      </div>
      <span style="font-size:10px;color:var(--slate);white-space:nowrap">${esc(inc.codigo)}</span>
    </div>
    ${fotos ? `<div style="display:flex;gap:5px;margin-top:10px">${fotos}</div>` : ""}
    <div class="card-meta">${esc(autor)}${inc.reporter?.planta ? " · " + esc(inc.reporter.planta) : ""} · ${ft}</div>
    ${asignadoTxt}
    ${btn}
  </div>`;
}

