// Init
window.addEventListener('load', async () => {
  applyTranslations();
  const tieneP = cargarPerfilDispositivo();
  if (!tieneP) {
    showStep('step0');
  } else {
    prefillNombre();
  }
  try {
    const r = await fetch(`${API}/h/${token}/info`);
    if (r.ok) {
      const d = await r.json();
      habitacion = d.habitacion;
      document.getElementById('h-title').textContent = `Hotel Demo · Hab. ${habitacion}`;
    }
  } catch {}
});
