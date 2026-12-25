function onFotosSel(e, tipo) {
  const arr = tipo === 'mant' ? fotosMant : fotosLimp;
  for (const f of e.target.files) { if (arr.length < 3) arr.push(f); }
  e.target.value = '';
  renderFotosGridHuesped(tipo);
}

function quitarFoto(tipo, idx) {
  const arr = tipo === 'mant' ? fotosMant : fotosLimp;
  arr.splice(idx, 1);
  renderFotosGridHuesped(tipo);
}

function renderFotosGridHuesped(tipo) {
  const arr = tipo === 'mant' ? fotosMant : fotosLimp;
  const grid = document.getElementById(tipo === 'mant' ? 'fotos-grid-mant' : 'fotos-grid-limp');
  const btn = document.getElementById(tipo === 'mant' ? 'btn-add-foto-mant' : 'btn-add-foto-limp');
  grid.innerHTML = arr.map((f, i) => {
    const url = URL.createObjectURL(f);
    return `<div class="foto-thumb"><img src="${url}"><button type="button" class="foto-del" data-click="quitarFoto" data-args="${esc(tipo)}|${i}">×</button></div>`;
  }).join('');
  if (btn) btn.style.display = arr.length >= 3 ? 'none' : 'block';
}

// ── Subida y aviso si alguna falla ───────────────────────────
let fotosPendientes = [];   // no han llegado (red, servidor): se pueden reintentar
let fotosRechazadas = 0;    // el servidor dice que no son fotos válidas: reintentar no sirve
let fotosRecuperadas = false;
let incidenciaDeFotos = null;

async function subirFotosHuesped(incidenciaId, fotos) {
  incidenciaDeFotos = incidenciaId;
  fotosPendientes = [];
  for (const f of fotos) {
    let estado = 0;
    try {
      const fd = new FormData();
      fd.append('file', f);
      estado = (await fetch(`${API}/h/${token}/fotos/${incidenciaId}`, { method: 'POST', body: fd })).status;
    } catch {}
    if (estado === 400 || estado === 413) fotosRechazadas++;
    else if (estado !== 200) fotosPendientes.push(f);
  }
  pintarAvisoFotos();
}

function pintarAvisoFotos() {
  const lineas = [];
  if (fotosPendientes.length) lineas.push(t('fotos_pendientes').replace('{n}', fotosPendientes.length));
  if (fotosRechazadas) lineas.push(t('fotos_rechazadas').replace('{n}', fotosRechazadas));
  if (!lineas.length && fotosRecuperadas) lineas.push(t('fotos_ok'));
  document.getElementById('aviso-fotos').style.display = lineas.length ? 'block' : 'none';
  document.getElementById('aviso-fotos-texto').textContent = lineas.join(' ');
  const btn = document.getElementById('btn-reintentar-fotos');
  btn.textContent = t('fotos_reintentar');
  btn.style.display = fotosPendientes.length ? 'block' : 'none';
}

async function reintentarFotos() {
  const btn = document.getElementById('btn-reintentar-fotos');
  btn.disabled = true;
  fotosRecuperadas = true;
  await subirFotosHuesped(incidenciaDeFotos, fotosPendientes);
  btn.disabled = false;
}

function olvidarAvisoFotos() {
  fotosPendientes = []; fotosRechazadas = 0; fotosRecuperadas = false; incidenciaDeFotos = null;
  pintarAvisoFotos();
}
