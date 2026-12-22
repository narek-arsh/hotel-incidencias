// ── Traducción con MyMemory (gratuito, sin API key) ───────────
async function traducirTexto(texto, elementId, idiomaOrigen) {
  const el = document.getElementById(elementId);
  if (!el) return;
  el.style.display = "block";
  el.textContent = "Traduciendo...";
  try {
    const origen = idiomaOrigen || "en";
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(texto)}&langpair=${encodeURIComponent(origen)}|es`;
    const r = await fetch(url);
    const d = await r.json();
    const traduccion = d.responseData?.translatedText;
    if (traduccion && traduccion !== texto) {
      el.textContent = "🇪🇸 " + traduccion;
    } else {
      el.textContent = "No se pudo traducir.";
    }
  } catch {
    el.textContent = "Error de conexión al traducir.";
  }
}

