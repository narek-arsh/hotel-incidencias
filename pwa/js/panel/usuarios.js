// ── Usuarios (admin) ────────────────────────────────────────────
let usuarioParaResetId = null;

async function cargarUsuarios() {
  cargarUsoAlmacenamiento();
  const l = document.getElementById("usuarios-lista");
  l.innerHTML = `<div class="loading">${tr("Cargando...")}</div>`;
  try {
    const r = await fetch(`${API}/api/admin/usuarios`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    if (r.status === 403) { l.innerHTML = `<div class="empty">${tr("Sin permisos.")}</div>`; return; }
    const data = await r.json();
    if (!data.length) { l.innerHTML = `<div class="empty">${tr("Sin usuarios todavía.")}</div>`; return; }
    l.innerHTML = data.map(u => `
      <div class="card" style="display:flex;align-items:center;gap:10px;${u.activo?'':'opacity:0.5'}">
        <div style="flex:1">
          <div style="font-weight:600;color:var(--ink);font-size:13px">${esc(u.nombre)}</div>
          <div style="font-size:11px;color:var(--slate);margin-top:2px">${esc(u.username)} · ${ROL_LABELS[u.rol]||u.rol}${u.planta ? ' · '+esc(u.planta) : ''}</div>
        </div>
        <button type="button" data-nombre="${esc(u.nombre)}" onclick="abrirResetUsuario(${u.id}, this.dataset.nombre)" style="background:none;border:1px solid var(--border);border-radius:var(--r);padding:6px 10px;font-size:11px;color:var(--slate);cursor:pointer">${tr("Contraseña")}</button>
        <label class="toggle">
          <input type="checkbox" ${u.activo?'checked':''} onchange="toggleUsuario(${u.id}, ${u.activo})">
          <span class="track" style="background:${u.activo?'var(--emerald)':'#ccc'}" onclick="this.previousElementSibling.dispatchEvent(new Event('change'))"></span>
          <span class="knob" style="left:${u.activo?'18px':'2px'}"></span>
        </label>
      </div>
    `).join("");
  } catch { l.innerHTML = `<div class="empty">${tr("Error de conexión.")}</div>`; }
}

async function toggleUsuario(uid, activoActual) {
  const r = await fetch(`${API}/api/admin/usuarios/${uid}`, {
    method:"PATCH", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({activo: !activoActual})
  });
  if (r.ok) cargarUsuarios();
}

function abrirResetUsuario(uid, nombre) {
  usuarioParaResetId = uid;
  document.getElementById("reset-usuario-titulo").textContent = tr("Contraseña de {nombre}", {nombre});
  document.getElementById("ru-nueva").value = "";
  document.getElementById("ru-conf").value = "";
  document.getElementById("ru-err").style.display = "none";
  openSheet("sheet-reset-usuario");
}

async function resetUsuarioPw() {
  const nueva = document.getElementById("ru-nueva").value;
  const conf = document.getElementById("ru-conf").value;
  const err = document.getElementById("ru-err");
  err.style.display = "none";
  if (!nueva || nueva !== conf) { err.textContent = tr("Las contraseñas no coinciden."); err.style.display = "block"; return; }
  if (nueva.length < 6) { err.textContent = tr("Mínimo 6 caracteres."); err.style.display = "block"; return; }
  const r = await fetch(`${API}/api/admin/usuarios/${usuarioParaResetId}`, {
    method:"PATCH", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({password: nueva})
  });
  if (r.ok) { closeSheet("sheet-reset-usuario"); }
  else { const d = await r.json(); err.textContent = trError(d); err.style.display = "block"; }
}

async function cargarUsoAlmacenamiento() {
  const banner = document.getElementById("storage-banner");
  try {
    const r = await fetch(`${API}/api/fotos/sistema/uso-almacenamiento`, {headers:{"Authorization":`Bearer ${token}`}});
    if (!r.ok) { banner.style.display = "none"; return; }
    const d = await r.json();
    const pct = d.porcentaje_usado;
    const color = pct >= 80 ? "var(--crimson)" : pct >= 50 ? "var(--gold)" : "var(--emerald)";
    const bg = pct >= 80 ? "var(--crim-bg)" : pct >= 50 ? "var(--gold-bg)" : "var(--emer-bg)";
    banner.style.display = "block";
    banner.innerHTML = `
      <div style="background:${bg};border:1px solid ${color}33;border-radius:var(--r);padding:12px 14px">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
          <span style="font-size:12px;font-weight:700;color:${color}">${tr("Almacenamiento de fotos")}</span>
          <span style="font-size:12px;font-weight:700;color:${color}">${pct}%</span>
        </div>
        <div style="background:#0001;border-radius:4px;height:6px;overflow:hidden">
          <div style="width:${Math.min(pct,100)}%;height:100%;background:${color}"></div>
        </div>
        <div style="font-size:11px;color:var(--slate);margin-top:6px">
          ${tr("{usado} GB de {total} GB usados", {usado: (d.almacenamiento_usado_mb/1024).toFixed(2), total: (d.almacenamiento_limite_mb/1024).toFixed(0)})}
          ${d.alerta ? ' · ' + tr("Considera ampliar el plan o liberar espacio") : ''}
        </div>
      </div>
    `;
  } catch { banner.style.display = "none"; }
}

async function crearUsuario() {
  const nombre = document.getElementById("nu-nombre").value.trim();
  const username = document.getElementById("nu-username").value.trim();
  const password = document.getElementById("nu-password").value;
  const rol = document.getElementById("nu-rol").value;
  const planta = document.getElementById("nu-planta").value.trim();
  const err = document.getElementById("nu-err");
  err.style.display = "none";
  if (!nombre || !username || !password) { err.textContent = tr("Nombre, usuario y contraseña son obligatorios."); err.style.display = "block"; return; }
  if (password.length < 6) { err.textContent = tr("La contraseña debe tener al menos 6 caracteres."); err.style.display = "block"; return; }
  const r = await fetch(`${API}/api/admin/usuarios`, {
    method:"POST", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({ nombre, username, password, rol, planta: planta || null })
  });
  if (r.ok) {
    closeSheet("sheet-nuevo-usuario");
    ["nu-nombre","nu-username","nu-password","nu-planta"].forEach(id => document.getElementById(id).value = "");
    cargarUsuarios();
  } else {
    const d = await r.json();
    err.textContent = trError(d, "Error al crear usuario"); err.style.display = "block";
  }
}

