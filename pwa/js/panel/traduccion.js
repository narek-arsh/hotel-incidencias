// ── Traducir al idioma de la pantalla lo que ha escrito otra persona ──
async function traducirTexto(texto, elementId) {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.style.display = "block";
  el.textContent = tr("Traduciendo...");
  try {
    el.textContent = await traducirFuera(texto, IDIOMA) || tr("No se pudo traducir.");
  } catch {
    el.textContent = tr("Error de conexión al traducir.");
  }
}
