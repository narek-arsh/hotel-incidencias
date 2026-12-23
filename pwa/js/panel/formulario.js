// ── Habitaciones para el formulario (select) ───────────────────
async function cargarHabitacionesParaForm() {
  try {
    const r = await fetch(`${API}/api/admin/habitaciones`, {headers:{"Authorization":`Bearer ${token}`}});
    if (!r.ok) return;
    const data = await r.json();
    const sel = document.getElementById("f-hab");
    sel.innerHTML = `<option value="">${tr("Selecciona habitación...")}</option>` +
      data.map(h => `<option value="${esc(h.numero)}">${esc(h.numero)}</option>`).join("");
  } catch {}
}

// ── Form ──────────────────────────────────────────────────────
function selTipo(btn) {
  document.querySelectorAll(".type-btn").forEach(b => b.classList.remove("sel"));
  btn.classList.add("sel"); tipoSel = btn.dataset.tipo;
  document.getElementById("otro-box").style.display = tipoSel === "otro" ? "block" : "none";
  if (tipoSel === "otro") document.getElementById("f-desc").focus();
}

function onFotoSel(e) {
  for (const f of e.target.files) { if (fotosNuevas.length < 3) fotosNuevas.push(f); }
  renderFotosGrid(); e.target.value = "";
}
function renderFotosGrid() {
  const g = document.getElementById("fotos-grid"); g.innerHTML = "";
  fotosNuevas.forEach(f => {
    const d = document.createElement("div"); d.className = "foto-thumb";
    const url = URL.createObjectURL(f);
    d.innerHTML = `<img src="${url}" onclick="openFotoViewer('${url}')">`;
    g.appendChild(d);
  });
  if (fotosNuevas.length < 3) {
    const a = document.createElement("div"); a.className = "foto-add";
    a.innerHTML = `<svg viewBox="0 0 24 24" style="width:22px;height:22px;stroke:currentColor;fill:none;stroke-width:1.5"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg><span>${tr("Añadir")}</span>`;
    a.onclick = () => document.getElementById("foto-input").click();
    g.appendChild(a);
  }
}

async function enviar() {
  const hab = document.getElementById("f-hab").value;
  const desc = document.getElementById("f-desc").value.trim();
  const notas = document.getElementById("f-notas").value.trim();
  const err = document.getElementById("form-err");
  const btn = document.getElementById("send-btn");
  err.style.display = "none";
  if (!hab) { err.textContent = tr("Selecciona la habitación."); err.style.display = "block"; return; }
  if (!tipoSel) { err.textContent = tr("Selecciona el tipo de incidencia."); err.style.display = "block"; return; }
  if (tipoSel === "otro" && !desc) { err.textContent = tr("Describe el problema."); err.style.display = "block"; return; }
  btn.disabled = true; btn.textContent = tr("Enviando...");
  try {
    const r = await fetch(`${API}/api/incidencias/`, {
      method: "POST",
      headers: {"Content-Type":"application/json","Authorization":`Bearer ${token}`},
      body: JSON.stringify({habitacion:hab, tipo:tipoSel, descripcion:tipoSel==="otro"?desc:null, notas:notas||null})
    });
    if (r.status === 401) { logout(); return; }
    const d = await r.json();
    if (!r.ok) { err.textContent = trError(d); err.style.display = "block"; return; }
    if (fotosNuevas.length) {
      for (const f of fotosNuevas) {
        await subirFotoStaff(d.id, f);
      }
    }
    document.getElementById("form-wrap").style.display = "none";
    document.getElementById("form-ok").style.display = "block";
  } catch { err.textContent = tr("Error de conexión."); err.style.display = "block"; }
  finally { btn.disabled = false; btn.textContent = tr("Enviar aviso"); }
}

function resetForm() {
  document.getElementById("f-hab").value = "";
  document.getElementById("f-desc").value = "";
  document.getElementById("f-notas").value = "";
  document.querySelectorAll(".type-btn").forEach(b => b.classList.remove("sel"));
  document.getElementById("otro-box").style.display = "none";
  tipoSel = null; fotosNuevas = [];
  renderFotosGrid();
  document.getElementById("form-wrap").style.display = "block";
  document.getElementById("form-ok").style.display = "none";
}

