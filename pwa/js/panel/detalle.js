// ── Detalle gestión (mantenimiento/admin) ───────────────────────
let estadoPendiente = null;
let estadoPendienteGob = null;
let prioPendiente = null;

async function abrirDetalle(id) {
  fotoComentarioSel = null;
  const inc = cache.find(i => i.id === id);
  if (!inc) return;
  estadoPendiente = inc.estado;
  prioPendiente = inc.prioridad;
  const esLimpieza = inc.tipo_solicitud === "limpieza";
  const tipo = esLimpieza ? (TIPOS_LIMPIEZA[inc.tipo_limpieza] || tr("🧹 Solicitud de limpieza")) : (inc.tipo === "otro" ? (inc.descripcion||tr("Otro")) : (TIPOS[inc.tipo]||inc.tipo));
  const fotos = inc.fotos||[];
  const fotosHtml = fotos.map(f=>`<div class="foto-thumb"><img src="${esc(f.url)}" onclick="openFotoViewer(this.src)"></div>`).join("");
  const addBtn = fotos.length < 3 ? `<div class="foto-add" onclick="triggerFotoMant(${id})" style="aspect-ratio:1;max-width:72px"><svg viewBox="0 0 24 24" style="width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.5"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg><span>${tr("Añadir")}</span></div>` : "";
  const estados = esLimpieza ? ["recibido","en_curso","resuelto"] : ["recibido","en_curso","esperando_material","resuelto"];
  const prios = ["urgente","normal","baja"];
  const prioLabels = {urgente:tr("Urgente"), normal:tr("Normal"), baja:tr("Sin prisa")};
  const puedeAsignar = usuario.rol === "admin" && esLimpieza;

  document.getElementById("sheet-detalle-body").innerHTML = `
    <div class="sheet-title">${esc(tr("Hab. {n}", {n: inc.habitacion}))} — ${esc(tipo)}<button type="button" class="sheet-close" onclick="closeSheet('sheet-detalle')">×</button></div>
    <p style="font-size:11px;color:var(--slate);margin-bottom:10px">${esc(inc.codigo)} · ${esc(inc.reporter?.nombre||inc.nombre_huesped)} · ${ROL_LABELS[inc.reporter?.rol]||(inc.origen==="huesped"?tr("Huésped"):"")}</p>
    ${inc.asignado ? `<p style="font-size:12px;color:var(--slate);margin-bottom:14px">${tr("Asignada a")} <b>${esc(inc.asignado.nombre)}</b></p>` : ""}
    ${puedeAsignar ? `
      <span class="section-label">${tr("Asignar a limpiadora")}</span>
      <div style="display:flex;gap:6px;margin-bottom:14px">
        <select id="sel-limpiadora-${id}" style="flex:1;padding:8px;border:1px solid var(--border);border-radius:var(--r);font-size:13px"><option value="">${tr("Cargando...")}</option></select>
        <button type="button" class="btn btn-secondary btn-sm" style="width:auto;padding:0 14px;margin-top:0" onclick="asignarLimpiadora(${id})">${tr("Asignar")}</button>
      </div>
    ` : ""}
    <span class="section-label">${tr("Prioridad")}</span>
    <div class="prio-row" id="prio-grid-detalle" style="margin-bottom:14px">
      ${prios.map(p=>`<button type="button" class="prio-btn prio-${p} ${inc.prioridad===p?'sel-'+p:''}" data-prio="${p}" onclick="selPrioDetalle(this)">${prioLabels[p]}</button>`).join("")}
    </div>
    <span class="section-label">${tr("Estado actual: {estado}", {estado: ESTADOS[inc.estado]||inc.estado})}</span>
    <div class="estado-grid" id="estado-grid-detalle" style="margin-bottom:14px">
      ${estados.map(e=>`<button type="button" class="estado-btn ${inc.estado===e?'sel-'+e:''}" data-estado="${e}" onclick="selEstadoDetalle(this)">${ESTADOS[e]}</button>`).join("")}
    </div>
    ${inc.origen === "huesped" ? `
      <span class="section-label">${tr("Nota para el cliente")} <span style="text-transform:none;font-weight:400">${tr("(el huésped la ve traducida a su idioma)")}</span></span>
      <div class="field" style="margin-bottom:14px">
        <textarea id="nota-cliente-inp" rows="2" placeholder="${tr("Ej: Ya hemos arreglado el grifo, gracias por avisarnos.")}">${esc(inc.nota_cliente)}</textarea>
        <button type="button" class="btn btn-secondary btn-sm" onclick="guardarNotaCliente(${id})" style="margin-top:6px">${tr("Enviar nota al cliente")}</button>
      </div>
    ` : ""}
    <span class="section-label">${tr("Conversación")}</span>
    <div id="comentarios-lista" style="margin-bottom:10px;max-height:260px;overflow-y:auto">
      ${comentariosInternosHtml(inc.comentarios_internos || [], inc.origen === "huesped" ? inc.descripcion : inc.notas, inc.reporter?.nombre || inc.nombre_huesped, inc.id)}
    </div>
    <div class="field" style="margin-bottom:14px">
      <textarea id="nuevo-comentario" rows="2" placeholder="${tr("Escribe un mensaje (opcional)...")}"></textarea>
      <div style="display:flex;align-items:center;gap:8px;margin-top:6px">
        <input type="file" id="foto-comentario-inp" accept="image/jpeg,image/png,image/webp" capture="environment" style="display:none" onchange="onFotoComentarioSel(event)">
        <button type="button" onclick="document.getElementById('foto-comentario-inp').click()" style="background:none;border:1px solid var(--border);border-radius:var(--r);padding:6px 10px;font-size:11px;cursor:pointer;color:var(--slate)">${tr("📎 Adjuntar foto")}</button>
        <span id="foto-comentario-nombre" style="font-size:11px;color:var(--slate)"></span>
      </div>
    </div>
    <button type="button" class="btn btn-primary" onclick="guardarEstado(${id})" style="margin-bottom:18px">${tr("Guardar cambios")}</button>
    <span class="section-label">${tr("Fotos")}</span>
    <div class="foto-grid">${fotosHtml}${addBtn}</div>
    <input type="file" id="foto-mant-inp" accept="image/jpeg,image/png,image/webp" capture="environment" style="display:none" onchange="onFotoMant(event,${id})">
  `;
  openSheet("sheet-detalle");
  if (puedeAsignar) cargarLimpiadorasEnSelect(id, inc.asignado?.id);
}

function comentariosInternosHtml(comentarios, notaApertura, autorApertura, incId) {
  let html = "";
  if (notaApertura) {
    const translateId = `transl-${incId || 'nota'}`;
    html += `
      <div style="background:var(--emer-bg);border-radius:var(--r);padding:8px 10px;margin-bottom:6px;border-left:3px solid var(--emerald)">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:3px">
          <span style="font-size:11px;font-weight:700;color:var(--emerald)">${esc(autorApertura||tr("Reportante"))} · ${tr("Aviso inicial")}</span>
          <button data-texto="${esc(notaApertura)}" onclick="traducirTexto(this.dataset.texto,'${translateId}')" style="background:none;border:1px solid var(--emerald);border-radius:2px;color:var(--emerald);font-size:10px;font-weight:700;padding:2px 7px;cursor:pointer">${tr("Traducir")}</button>
        </div>
        <div style="font-size:13px;color:var(--text);line-height:1.4">${esc(notaApertura)}</div>
        <div id="${translateId}" style="display:none;margin-top:6px;padding-top:6px;border-top:1px solid var(--emerald)33;font-size:12px;color:var(--emerald);font-style:italic"></div>
      </div>
    `;
  }
  if (!comentarios.length && !notaApertura) {
    return `<p style="font-size:12px;color:var(--slate)">${tr("Sin mensajes todavía.")}</p>`;
  }
  html += comentarios.map(c => {
    const esAdmin = c.autor_rol === "admin";
    const esGobernanta = c.autor_rol === "gobernanta";
    const bg = esAdmin ? 'var(--gold-bg)' : esGobernanta ? '#EDE4F7' : 'var(--slate-bg)';
    const fg = esAdmin ? 'var(--gold)' : esGobernanta ? '#6B3FA0' : 'var(--ink)';
    const sufijo = esAdmin ? ' · Admin' : esGobernanta ? ' · ' + tr("Gobernanta") : '';
    const fecha = parseUTC(c.fecha);
    const horaStr = fecha.toLocaleDateString(LOCALES[IDIOMA], {day:"2-digit",month:"2-digit"}) + " " + fecha.toLocaleTimeString(LOCALES[IDIOMA], {hour:"2-digit",minute:"2-digit"});
    return `
      <div style="background:${bg};border-radius:var(--r);padding:8px 10px;margin-bottom:6px">
        <div style="display:flex;justify-content:space-between;gap:8px;margin-bottom:3px">
          <span style="font-size:11px;font-weight:700;color:${fg}">${esc(c.autor)}${sufijo}</span>
          <span style="font-size:10px;color:var(--slate)">${horaStr}</span>
        </div>
        <div style="font-size:13px;color:var(--text);line-height:1.4">${esc(c.texto.startsWith("📌") ? trServidor(c.texto) : c.texto)}</div>
      </div>
    `;
  }).join("");
  return html;
}

let fotoComentarioSel = null;

function onFotoComentarioSel(e) {
  fotoComentarioSel = e.target.files[0] || null;
  const nombreEl = document.getElementById("foto-comentario-nombre");
  if (nombreEl) nombreEl.textContent = fotoComentarioSel ? "📷 " + fotoComentarioSel.name : "";
}

// Devuelve la foto guardada o null. Si falla, lo dice: antes se perdía en silencio.
async function subirFotoStaff(id, file) {
  let motivo = tr("Error de conexión.");
  try {
    const fd = new FormData();
    fd.append("file", file);
    const r = await fetch(`${API}/api/fotos/${id}`, {
      method: "POST",
      headers: {"Authorization": `Bearer ${token}`},
      body: fd,
    });
    if (r.ok) return await r.json();
    motivo = r.status < 500 ? trError(await r.json()) : tr("Error del servidor.");
  } catch {}
  alert(`${tr("La foto «{nombre}» no se ha podido subir.", {nombre: file.name})} ${motivo}`);
  return null;
}

async function enviarComentario(id, texto) {
  const r = await fetch(`${API}/api/incidencias/${id}/comentarios`, {
    method:"POST", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({texto})
  });
  if (r.ok) return await r.json();
  return null;
}

// Sube la foto adjunta (si hay) y envía el texto (si hay). Devuelve la incidencia actualizada.
async function enviarComentarioConFoto(id, texto) {
  let subioFoto = false;
  if (fotoComentarioSel) {
    subioFoto = !!await subirFotoStaff(id, fotoComentarioSel);
    fotoComentarioSel = null;
    const nombreEl = document.getElementById("foto-comentario-nombre");
    if (nombreEl) nombreEl.textContent = "";
  }
  if (texto) {
    return await enviarComentario(id, texto);
  }
  if (subioFoto) {
    const r = await fetch(`${API}/api/incidencias/${id}`, {headers:{"Authorization":`Bearer ${token}`}});
    return r.ok ? await r.json() : null;
  }
  return null;
}

function selPrioDetalle(btn) {
  document.querySelectorAll("#prio-grid-detalle .prio-btn").forEach(b => { b.className = "prio-btn prio-" + b.dataset.prio; });
  btn.classList.add("sel-" + btn.dataset.prio);
  prioPendiente = btn.dataset.prio;
}
function selEstadoDetalle(btn) {
  document.querySelectorAll("#estado-grid-detalle .estado-btn").forEach(b => { b.className = "estado-btn"; });
  btn.classList.add("sel-" + btn.dataset.estado);
  estadoPendiente = btn.dataset.estado;
}

async function guardarEstado(id) {
  const texto = document.getElementById("nuevo-comentario").value.trim();
  const notaClienteEl = document.getElementById("nota-cliente-inp");
  const notaCliente = notaClienteEl ? notaClienteEl.value.trim() : null;

  const r = await fetch(`${API}/api/incidencias/${id}/estado`, {
    method:"PATCH", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({estado: estadoPendiente, prioridad: prioPendiente, nota_cliente: notaCliente})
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
  renderTodas();
}

function triggerFotoMant() { document.getElementById("foto-mant-inp").click(); }
async function onFotoMant(e, id) {
  const f = e.target.files[0]; if (!f) return;
  const foto = await subirFotoStaff(id, f);
  if (foto) {
    const inc = cache.find(i => i.id === id);
    if (inc) { inc.fotos = inc.fotos||[]; inc.fotos.push(foto); }
    abrirDetalle(id);
  }
  e.target.value = "";
}

