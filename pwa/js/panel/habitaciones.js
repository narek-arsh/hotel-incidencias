// ── Habitaciones (admin) ─────────────────────────────────────────
async function cargarHabitaciones() {
  const l = document.getElementById("habitaciones-lista");
  l.innerHTML = `<div class="loading">${tr("Cargando...")}</div>`;
  try {
    const r = await fetch(`${API}/api/admin/habitaciones`, {headers:{"Authorization":`Bearer ${token}`}});
    if (r.status === 401) { logout(); return; }
    habitacionesCache = await r.json();
    if (!habitacionesCache.length) { l.innerHTML = `<div class="empty">${tr("Sin habitaciones todavía. Añade la primera.")}</div>`; return; }
    l.innerHTML = habitacionesCache.map(h => `
      <div class="card" style="display:flex;align-items:center;gap:10px;padding:10px 14px;margin-bottom:6px">
        <div style="font-weight:700;color:var(--ink);font-size:14px;flex:1">${esc(tr("Hab. {n}", {n: h.numero}))}</div>
        ${h.token ? `<button data-token="${esc(h.token)}" data-numero="${esc(h.numero)}" onclick="verQR(this.dataset.token,this.dataset.numero)" style="background:none;border:1px solid var(--border);border-radius:var(--r);padding:5px 10px;font-size:11px;font-weight:600;color:var(--slate);cursor:pointer">QR</button>` : ""}
        <span onclick="eliminarHabitacion(${h.id})" style="cursor:pointer;color:var(--crimson);font-weight:700;font-size:18px;line-height:1">×</span>
      </div>
    `).join("");
  } catch { l.innerHTML = `<div class="empty">${tr("Error de conexión.")}</div>`; }
}

function enlaceHuesped(tok) { return `${API}/h/${tok}`; }

function verQR(tok, numero) {
  const url = enlaceHuesped(tok);
  const html = `
    <div class="sheet-title">${esc(tr("QR Hab. {n}", {n: numero}))}<button class="sheet-close" onclick="closeSheet('sheet-qr')">×</button></div>
    <div style="text-align:center;padding:20px 0">
      <div id="qr-canvas" style="display:inline-block;padding:12px;background:#fff;border:1px solid var(--border);border-radius:var(--r2)"></div>
      <p style="font-size:11px;color:var(--slate);margin-top:12px;word-break:break-all">${url}</p>
      <button data-numero="${esc(numero)}" onclick="descargarQR(this.dataset.numero)" class="btn btn-primary btn-sm" style="margin-top:16px;width:auto;padding:8px 20px">${tr("Descargar QR")}</button>
    </div>
  `;
  document.getElementById("sheet-qr-body").innerHTML = html;
  openSheet("sheet-qr");
  // Generar QR con librería externa
  const script = document.getElementById("qrcode-script");
  const render = () => {
    new QRCode(document.getElementById("qr-canvas"), {
      text: url, width: 200, height: 200,
      colorDark: "#222222", colorLight: "#ffffff",
      correctLevel: QRCode.CorrectLevel.M
    });
  };
  if (!script) {
    const s = document.createElement("script");
    s.id = "qrcode-script";
    s.src = "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js";
    s.onload = render;
    document.head.appendChild(s);
  } else {
    render();
  }
}

function descargarQR(numero) {
  const canvas = document.querySelector("#qr-canvas canvas");
  if (!canvas) return;
  const a = document.createElement("a");
  a.href = canvas.toDataURL("image/png");
  a.download = `QR_hab_${numero}.png`;
  a.click();
}

async function eliminarHabitacion(hid) {
  const r = await fetch(`${API}/api/admin/habitaciones/${hid}`, {method:"DELETE", headers:{"Authorization":`Bearer ${token}`}});
  if (r.ok) cargarHabitaciones();
}

async function crearHabitaciones() {
  const raw = document.getElementById("nh-numeros").value.trim();
  const err = document.getElementById("nh-err");
  const ok = document.getElementById("nh-ok");
  err.style.display = "none"; ok.style.display = "none";
  if (!raw) { err.textContent = tr("Introduce al menos un número."); err.style.display = "block"; return; }
  const numeros = raw.split(/[\n,]+/).map(s => s.trim()).filter(Boolean);
  const r = await fetch(`${API}/api/admin/habitaciones/bulk`, {
    method:"POST", headers:{"Content-Type":"application/json","Authorization":`Bearer ${token}`},
    body: JSON.stringify({numeros})
  });
  if (r.ok) {
    const d = await r.json();
    ok.textContent = tr("{n} habitación(es) añadida(s).", {n: d.total});
    ok.style.display = "block";
    document.getElementById("nh-numeros").value = "";
    cargarHabitaciones();
    setTimeout(() => closeSheet("sheet-nueva-habitacion"), 900);
  } else {
    const d = await r.json();
    err.textContent = trError(d); err.style.display = "block";
  }
}

