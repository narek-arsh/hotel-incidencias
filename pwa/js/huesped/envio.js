async function enviarMant() {
  const err = document.getElementById('err-mant');
  err.style.display = 'none';
  if (!tipoMantSel) { err.textContent = t('err_tipo'); err.style.display = 'block'; return; }
  const desc = document.getElementById('f-desc-mant').value.trim();
  if (tipoMantSel === 'otro' && !desc) { err.textContent = t('err_desc'); err.style.display = 'block'; return; }
  const notas = document.getElementById('f-notas-mant').value.trim();
  const nombre = document.getElementById('f-nombre-mant').value.trim();
  const btn = document.getElementById('btn-send-mant');
  btn.disabled = true;
  try {
    const r = await fetch(`${API}/h/${token}`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        tipo_solicitud: 'mantenimiento',
        tipo: tipoMantSel,
        descripcion: tipoMantSel === 'otro' ? desc : (notas || null),
        nombre_huesped: nombre || null,
        idioma: lang,
        dispositivo_id: deviceId,
      })
    });
    const d = await r.json();
    if (!r.ok) { err.textContent = typeof d.detail === 'string' ? trServidor(d.detail, lang) : t('err_conexion'); err.style.display = 'block'; return; }
    if (fotosMant.length) await subirFotosHuesped(d.id, fotosMant);
    mostrarExito(d.codigo);
  } catch { err.textContent = t('err_conexion'); err.style.display = 'block'; }
  finally { btn.disabled = false; }
}

async function enviarLimp() {
  const err = document.getElementById('err-limp');
  err.style.display = 'none';
  if (!tipoLimpSel) { err.textContent = t('err_tipo_limp'); err.style.display = 'block'; return; }
  const desc = document.getElementById('f-desc-limp').value.trim();
  if (tipoLimpSel === 'otro' && !desc) { err.textContent = t('err_desc'); err.style.display = 'block'; return; }
  const notas = document.getElementById('f-notas-limp').value.trim();
  const nombre = document.getElementById('f-nombre-limp').value.trim();
  const btn = document.getElementById('btn-send-limp');
  btn.disabled = true;
  try {
    const r = await fetch(`${API}/h/${token}`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        tipo_solicitud: 'limpieza',
        tipo_limpieza: tipoLimpSel,
        descripcion: tipoLimpSel === 'otro' ? desc : (notas || null),
        nombre_huesped: nombre || null,
        idioma: lang,
        dispositivo_id: deviceId,
      })
    });
    const d = await r.json();
    if (!r.ok) { err.textContent = typeof d.detail === 'string' ? trServidor(d.detail, lang) : t('err_conexion'); err.style.display = 'block'; return; }
    if (fotosLimp.length) await subirFotosHuesped(d.id, fotosLimp);
    mostrarExito(d.codigo);
  } catch { err.textContent = t('err_conexion'); err.style.display = 'block'; }
  finally { btn.disabled = false; }
}

function mostrarExito(codigo) {
  document.getElementById('codigo-valor').textContent = codigo;
  document.getElementById('codigo-box').style.display = 'inline-block';
  showStep('step3');
}

function resetForm() {
  tipoSolSel = null; tipoMantSel = null; tipoLimpSel = null;
  ['f-desc-mant','f-notas-mant','f-nombre-mant','f-desc-limp','f-notas-limp','f-nombre-limp'].forEach(id => {
    document.getElementById(id).value = '';
  });
  fotosMant = []; fotosLimp = [];
  renderFotosGridHuesped('mant'); renderFotosGridHuesped('limp');
  olvidarAvisoFotos();
  document.getElementById('otro-box').style.display = 'none';
  document.getElementById('otro-box-limp').style.display = 'none';
  showStep('step1');
}

