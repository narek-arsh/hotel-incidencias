// ── Tabs ──────────────────────────────────────────────────────
function showTab(t) {
  ["nueva","mis","todas-gob","historico"].forEach(x => {
    document.getElementById("tab-"+x).style.display = x===t ? "block" : "none";
    document.getElementById("nav-"+x).classList.toggle("active", x===t);
  });
  if (t === "mis") cargarMis();
  if (t === "todas-gob") { buildFiltrosGob(); cargarTodasGob(); }
  if (t === "historico") cargarHistorico();
}
function showTabMant(t) {
  ["todas","resueltas","usuarios","habitaciones"].forEach(x => {
    document.getElementById("tab-"+x).style.display = x===t ? "block" : "none";
    document.getElementById("nav-"+x).classList.toggle("active", x===t);
  });
  if (t === "resueltas") cargarResueltas();
  if (t === "usuarios") cargarUsuarios();
  if (t === "habitaciones") cargarHabitaciones();
}

