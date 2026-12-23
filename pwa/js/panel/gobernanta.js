// ── Todas las incidencias para gobernanta (solo lectura, su propia pestaña) ──
let filtroGobSel = "todos";

function buildFiltrosGob() {
  const opts = [["todos",tr("Todos")],["recibido",tr("Recibidos")],["asignado",tr("Asignados")],["en_curso",tr("En curso")],["resuelto",tr("Resueltos")]];
  document.getElementById("filtros-gob").innerHTML = opts.map(([k,l]) => `<span class="chip ${k===filtroGobSel?'sel':''}" onclick="setFiltroGob('${k}')">${l}</span>`).join("");
}
function setFiltroGob(f) { filtroGobSel = f; buildFiltrosGob(); renderTodasGob(); }

async function cargarTodasGob() {
  const l = document.getElementById("todas-gob-lista");
  avisoEnLista(l, "loading", tr("Cargando..."));
  try {
    const r = await fetch(`${API}/api/incidencias/`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    cache = await r.json();
    renderTodasGob();
  } catch { avisoEnLista(l, "empty", tr("Error de conexión.")); }
}

function renderTodasGob() {
  const l = document.getElementById("todas-gob-lista");
  let incs = cache;
  if (filtroGobSel === "todos") {
    incs = incs.filter(i => i.estado !== "resuelto");
  } else {
    incs = incs.filter(i => i.estado === filtroGobSel);
  }
  l.innerHTML = incs.length ? incs.map(i => cardHtml(i, true, false)).join("") : `<div class="empty">${tr("Sin incidencias en esta categoría.")}</div>`;
}

let limpiadorasCache = [];

function verDetalleLimpiadora(id) {
  fotoComentarioSel = null;
  const inc = cache.find(i => i.id === id);
  if (!inc) return;
  const tipo = inc.tipo_solicitud === "limpieza" ? (TIPOS_LIMPIEZA[inc.tipo_limpieza] || tr("🧹 Solicitud de limpieza")) : (inc.tipo === "otro" ? (inc.descripcion||tr("Otro")) : (TIPOS[inc.tipo]||inc.tipo));
  const fotos = (inc.fotos||[]).map(f=>`<div class="foto-thumb"><img src="${esc(f.url)}" onclick="openFotoViewer(this.src)"></div>`).join("");
  const comentarios = inc.comentarios_internos || [];
  const esPropia = inc.reporter && inc.reporter.id === usuario.id;
  const autorApertura = esPropia ? tr("Tu aviso inicial") : (inc.nombre_huesped ? tr("Huésped: {nombre}", {nombre: inc.nombre_huesped}) : (inc.reporter?.nombre || tr("Reportante")));
  const gestiona = puedeGestionarJS(inc);
  const puedeComentar = puedeComentarJS(inc);
  const puedeAsignar = usuario.rol === "gobernanta" && inc.tipo_solicitud === "limpieza";
  const estados = ["recibido","en_curso","resuelto"];
  estadoPendienteGob = inc.estado;

  document.getElementById("sheet-detalle-body").innerHTML = `
    <div class="sheet-title">${esc(tr("Hab. {n}", {n: inc.habitacion}))} — ${esc(tipo)}<button type="button" class="sheet-close" onclick="closeSheet('sheet-detalle')">×</button></div>
    <p style="font-size:11px;color:var(--slate);margin-bottom:10px">${esc(inc.codigo)}${!esPropia && inc.reporter ? ' · ' + esc(inc.reporter.nombre) : ''}</p>
    ${inc.asignado ? `<p style="font-size:12px;color:var(--slate);margin-bottom:14px">${tr("Asignada a")} <b>${esc(inc.asignado.nombre)}</b></p>` : ""}
    ${gestiona ? `
      <span class="section-label">${tr("Estado actual: {estado}", {estado: ESTADOS[inc.estado]||inc.estado})}</span>
      <div class="estado-grid" id="estado-grid-gob" style="margin-bottom:14px">
        ${estados.map(e=>`<button type="button" class="estado-btn ${inc.estado===e?'sel-'+e:''}" data-estado="${e}" onclick="selEstadoGob(this)">${ESTADOS[e]}</button>`).join("")}
      </div>
    ` : `
      <span class="section-label">${tr("Estado")}</span>
      <div style="margin-bottom:16px"><span class="badge badge-${inc.estado}" style="font-size:11px;padding:5px 10px">${ESTADOS[inc.estado]||inc.estado}</span></div>
    `}
    ${puedeAsignar ? `
      <span class="section-label">${tr("Asignar a limpiadora")}</span>
      <div style="display:flex;gap:6px;margin-bottom:14px">
        <select id="sel-limpiadora-${id}" style="flex:1;padding:8px;border:1px solid var(--border);border-radius:var(--r);font-size:13px"><option value="">${tr("Cargando...")}</option></select>
        <button type="button" class="btn btn-secondary btn-sm" style="width:auto;padding:0 14px;margin-top:0" onclick="asignarLimpiadora(${id})">${tr("Asignar")}</button>
      </div>
    ` : ""}
    ${inc.origen === "huesped" && gestiona ? `
      <span class="section-label">${tr("Nota para el cliente")} <span style="text-transform:none;font-weight:400">${tr("(el huésped la ve traducida a su idioma)")}</span></span>
      <div class="field" style="margin-bottom:14px">
        <textarea id="nota-cliente-inp" rows="2" placeholder="${tr("Ej: Ya hemos repuesto las toallas, gracias por avisarnos.")}">${esc(inc.nota_cliente)}</textarea>
        <button type="button" class="btn btn-secondary btn-sm" onclick="guardarNotaCliente(${id})" style="margin-top:6px">${tr("Enviar nota al cliente")}</button>
      </div>
    ` : ""}
    <span class="section-label">${tr("Conversación")}</span>
    <div style="margin-bottom:10px">${comentariosInternosHtml(comentarios, inc.origen === "huesped" ? inc.descripcion : inc.notas, autorApertura, inc.id)}</div>
    ${puedeComentar ? `
      <div class="field" style="margin-bottom:14px">
        <textarea id="nuevo-comentario-gob" rows="2" placeholder="${tr("Escribe un mensaje...")}"></textarea>
        <div style="display:flex;align-items:center;gap:8px;margin-top:6px">
          <input type="file" id="foto-comentario-inp" accept="image/jpeg,image/png,image/webp" capture="environment" style="display:none" onchange="onFotoComentarioSel(event)">
          <button type="button" onclick="document.getElementById('foto-comentario-inp').click()" style="background:none;border:1px solid var(--border);border-radius:var(--r);padding:6px 10px;font-size:11px;cursor:pointer;color:var(--slate)">${tr("📎 Adjuntar foto")}</button>
          <span id="foto-comentario-nombre" style="font-size:11px;color:var(--slate)"></span>
        </div>
        <button type="button" class="btn btn-secondary btn-sm" onclick="enviarComentarioGob(${id})" style="margin-top:6px">${tr("Enviar mensaje")}</button>
      </div>
    ` : ""}
    ${gestiona ? `<button type="button" class="btn btn-primary" onclick="guardarEstadoGob(${id})" style="margin-bottom:18px">${tr("Guardar cambios")}</button>` : ""}
    ${fotos ? `<span class="section-label">${tr("Fotos")}</span><div class="foto-grid">${fotos}</div>` : ""}
  `;
  openSheet("sheet-detalle");
  if (puedeAsignar) cargarLimpiadorasEnSelect(id, inc.asignado?.id);
}

function selEstadoGob(btn) {
  document.querySelectorAll("#estado-grid-gob .estado-btn").forEach(b => { b.className = "estado-btn"; });
  btn.classList.add("sel-" + btn.dataset.estado);
  estadoPendienteGob = btn.dataset.estado;
}

async function guardarEstadoGob(id) {
  const texto = document.getElementById("nuevo-comentario-gob")?.value.trim() || "";
  const notaClienteEl = document.getElementById("nota-cliente-inp");
  const notaCliente = notaClienteEl ? notaClienteEl.value.trim() : null;

  const r = await fetch(`${API}/api/incidencias/${id}/estado`, {
    method:"PATCH", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({estado: estadoPendienteGob, nota_cliente: notaCliente})
  });
  if (!r.ok) {
    let msg = tr("No se pudo guardar el cambio de estado.");
    try { const d = await r.json(); if (d.detail) msg = trError(d); } catch {}
    alert(msg);
    return;
  }
  let upd = await r.json();

  const upd2 = await enviarComentarioConFoto(id, texto);
  if (upd2) upd = upd2;

  const idx = cache.findIndex(i => i.id === id);
  if (idx >= 0) cache[idx] = upd;
  closeSheet("sheet-detalle");
  if (document.getElementById("tab-todas-gob").style.display !== "none") renderTodasGob();
  if (document.getElementById("tab-mis").style.display !== "none") cargarMis();
}

async function cargarLimpiadorasEnSelect(id, asignadoActualId) {
  const sel = document.getElementById(`sel-limpiadora-${id}`);
  if (!sel) return;
  try {
    if (!limpiadorasCache.length) {
      const r = await fetch(`${API}/api/admin/limpiadoras`, {headers:{"Authorization":`Bearer ${token}`}});
      if (r.ok) limpiadorasCache = await r.json();
    }
    sel.innerHTML = `<option value="">${tr("Selecciona limpiadora...")}</option>` +
      limpiadorasCache.map(l => `<option value="${l.id}" ${asignadoActualId===l.id?'selected':''}>${esc(l.nombre)}${l.planta?(' · '+esc(l.planta)):''}</option>`).join("");
  } catch { sel.innerHTML = `<option value="">${tr("Error al cargar")}</option>`; }
}

async function guardarNotaCliente(id) {
  const el = document.getElementById("nota-cliente-inp");
  if (!el) return;
  const inc = cache.find(i => i.id === id);
  if (!inc) return;
  const r = await fetch(`${API}/api/incidencias/${id}/estado`, {
    method:"PATCH", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({estado: inc.estado, nota_cliente: el.value.trim()})
  });
  if (!r.ok) {
    let msg = tr("No se pudo guardar la nota para el cliente.");
    try { const d = await r.json(); if (d.detail) msg = trError(d); } catch {}
    alert(msg);
    return;
  }
  const upd = await r.json();
  const idx = cache.findIndex(i => i.id === id);
  if (idx >= 0) cache[idx] = upd;
  alert(tr("Nota enviada al cliente."));
}

async function asignarLimpiadora(id) {
  const sel = document.getElementById(`sel-limpiadora-${id}`);
  const usuarioId = sel && sel.value;
  if (!usuarioId) return;
  const r = await fetch(`${API}/api/incidencias/${id}/asignar`, {
    method:"PATCH", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({usuario_id: parseInt(usuarioId)})
  });
  if (!r.ok) {
    let msg = tr("No se pudo asignar.");
    try { const d = await r.json(); if (d.detail) msg = trError(d); } catch {}
    alert(msg);
    return;
  }
  const upd = await r.json();
  const idx = cache.findIndex(i => i.id === id);
  if (idx >= 0) cache[idx] = upd;
  if (document.getElementById("screen-mantenimiento").classList.contains("active")) {
    abrirDetalle(id);
    renderTodas();
  } else {
    verDetalleLimpiadora(id);
    renderTodasGob();
  }
}

async function enviarComentarioGob(id) {
  const texto = document.getElementById("nuevo-comentario-gob").value.trim();
  if (!texto && !fotoComentarioSel) return;
  const upd = await enviarComentarioConFoto(id, texto);
  if (upd) {
    const idx = cache.findIndex(i => i.id === id);
    if (idx >= 0) cache[idx] = upd;
    verDetalleLimpiadora(id);
  }
}

