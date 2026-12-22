// ── Mis solicitudes ──────────────────────────────────────────
async function traducirSimple(texto, destino) {
  if (!texto || destino === 'es') return texto;
  try {
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(texto)}&langpair=es|${destino}`;
    const r = await fetch(url);
    const d = await r.json();
    return d.responseData?.translatedText || texto;
  } catch { return texto; }
}

function tipoLabelDe(item) {
  if (item.tipo_solicitud === 'limpieza') {
    return t('tipos_limp')[item.tipo_limpieza] || t('limp_title');
  }
  if (item.tipo === 'otro') return item.descripcion || t('mant_title');
  return t('tipos')[item.tipo] || item.tipo;
}

async function renderMiSolicitud(item) {
  const tipoLabel = tipoLabelDe(item);
  const estadoLabel = t('estados_huesped')[item.estado] || item.estado;
  const fecha = parseUTC(item.creado_en).toLocaleDateString(lang === 'en' ? 'en-GB' : 'es-ES', {day:'2-digit', month:'2-digit'});
  let notaHtml = '';
  if (item.nota_cliente) {
    const notaTraducida = await traducirSimple(item.nota_cliente, lang);
    notaHtml = `<div class="mis-nota">💬 ${esc(notaTraducida)}</div>`;
  }
  return `
    <div class="mis-item">
      <div class="mis-item-top">
        <span class="mis-item-tipo">${esc(tipoLabel)}</span>
        <span class="mis-item-badge mis-badge-${item.estado}">${esc(estadoLabel)}</span>
      </div>
      <div class="mis-item-fecha">${esc(item.codigo)} · ${fecha}</div>
      ${notaHtml}
    </div>
  `;
}

async function verMisSolicitudes() {
  showStep('stepMis');
  const l = document.getElementById('mis-solicitudes-lista');
  l.innerHTML = `<p style="font-size:12px;color:var(--slate)">${t('cargando')}</p>`;
  try {
    const r = await fetch(`${API}/h/${token}/mis-solicitudes?dispositivo_id=${encodeURIComponent(deviceId)}`);
    const data = await r.json();
    if (!data.length) {
      l.innerHTML = `<p style="font-size:12px;color:var(--slate)">${t('sin_solicitudes')}</p>`;
      return;
    }
    const items = await Promise.all(data.map(renderMiSolicitud));
    l.innerHTML = items.join('');
  } catch {
    l.innerHTML = `<p style="font-size:12px;color:var(--slate)">${t('err_conexion')}</p>`;
  }
}

