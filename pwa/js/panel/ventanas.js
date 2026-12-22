// ── Sheets / Overlays ─────────────────────────────────────────
function openSheet(id) {
  document.getElementById(id).classList.add("open");
  if (id === "sheet-perfil") actualizarEstadoNotif();
}
function closeSheet(id) { document.getElementById(id).classList.remove("open"); }
function closeOverlayOut(e, id) { if (e.target.id === id) closeSheet(id); }

// ── Foto viewer ───────────────────────────────────────────────
function openFotoViewer(url) { document.getElementById("foto-viewer-img").src = url; document.getElementById("foto-viewer").classList.add("open"); }
function closeFotoViewer() { document.getElementById("foto-viewer").classList.remove("open"); }

