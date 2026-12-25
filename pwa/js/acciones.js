// ── Botones sin código en el HTML ─────────────────────────────
// La política de contenido (CSP) no deja ejecutar onclick="...". El HTML solo dice qué acción
// quiere (data-click / data-change) y con qué datos (data-args, separados por "|").
(() => {
  const ACCIONES = new Set(`abrirDetalle abrirResetUsuario alternarAnterior asignarLimpiadora cambiarIdioma cambiarPw
    cargarHistorico cargarTodas cargarTodasGob closeFotoViewer closeOverlayOut closeSheet crearHabitaciones crearUsuario
    descargarQR doLogin eliminarHabitacion enviar enviarComentarioGob enviarLimp enviarMant goBack guardarEstado
    guardarEstadoGob guardarNotaCliente guardarPerfilInicial logout onFotoComentarioSel onFotoMant onFotoSel onFotosSel
    openFotoViewer openSheet pulsar quitarFoto reintentarFotos renderTodas resetForm resetUsuarioPw selEstadoDetalle
    selEstadoGob selPrioDetalle selSolicitud selTipo selTipoLimp selTipoMant setFiltro setFiltroGob setLang showStep
    showTab showTabMant toggleNotificaciones toggleUsuario traducirTexto triggerFotoMant verDetalleLimpiadora
    verMisSolicitudes verQR`.split(/\s+/));

  window.pulsar = id => document.getElementById(id).click();
  window.alternarAnterior = el => el.previousElementSibling.dispatchEvent(new Event("change", { bubbles: true }));

  function valor(t, el, ev) {
    if (t === "$el") return el;
    if (t === "$ev") return ev;
    if (t === "$src") return el.src;
    if (t.startsWith("$data.")) return el.dataset[t.slice(6)];
    if (t === "true" || t === "false") return t === "true";
    return /^-?\d+$/.test(t) ? Number(t) : t;
  }

  for (const tipo of ["click", "change"]) {
    document.addEventListener(tipo, ev => {
      const el = ev.target.closest?.(`[data-${tipo}]`);
      if (!el || !ACCIONES.has(el.dataset[tipo])) return;
      const args = el.dataset.args ? el.dataset.args.split("|").map(t => valor(t, el, ev)) : [];
      window[el.dataset[tipo]](...args);
    });
  }
})();
