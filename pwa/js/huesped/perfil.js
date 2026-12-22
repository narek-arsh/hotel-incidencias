// ── Perfil local del dispositivo (sin login real) ──────────────
function cargarPerfilDispositivo() {
  deviceId = localStorage.getItem('hotel_device_id');
  perfilNombre = localStorage.getItem('hotel_nombre');
  return !!(deviceId && perfilNombre);
}

function guardarPerfilInicial() {
  const nombre = document.getElementById('f-nombre-onboarding').value.trim();
  const err = document.getElementById('err-onboarding');
  if (!nombre) { err.textContent = t('err_nombre_requerido'); err.style.display = 'block'; return; }
  err.style.display = 'none';
  deviceId = crypto.randomUUID();
  perfilNombre = nombre;
  localStorage.setItem('hotel_device_id', deviceId);
  localStorage.setItem('hotel_nombre', nombre);
  prefillNombre();
  showStep('step1');
}

function prefillNombre() {
  if (!perfilNombre) return;
  const mant = document.getElementById('f-nombre-mant');
  const limp = document.getElementById('f-nombre-limp');
  if (mant && !mant.value) mant.value = perfilNombre;
  if (limp && !limp.value) limp.value = perfilNombre;
}

