// ── Avisos en tiempo real ─────────────────────────────────────
// El servidor solo dice que algo ha cambiado; la lista se vuelve a pedir a la API.
const REFRESCO_MS = 30000;  // red de seguridad por si se pierde un aviso
let avisoPendiente = null;
let esperaReconexion = 1000;

function pestanaVisible(id) { return document.getElementById("tab-" + id).style.display !== "none"; }

function refrescarLista() {
  if (!usuario) return;
  if (document.getElementById("screen-mantenimiento").classList.contains("active")) {
    if (pestanaVisible("todas")) cargarTodas();
    else if (pestanaVisible("resueltas")) cargarResueltas();
  } else {
    if (pestanaVisible("mis")) cargarMis();
    else if (pestanaVisible("todas-gob")) cargarTodasGob();
    else if (pestanaVisible("historico")) cargarHistorico();
  }
}

// Si llegan varios avisos seguidos se refresca una sola vez
function refrescarPronto() {
  clearTimeout(avisoPendiente);
  avisoPendiente = setTimeout(refrescarLista, 250);
}

function conectarTiempoReal() {
  const ws = new WebSocket(API.replace(/^http/, "ws") + "/ws");
  ws.onopen = () => ws.send(token);
  ws.onmessage = () => { esperaReconexion = 1000; refrescarPronto(); };
  ws.onclose = e => {
    if (e.code === 4001) { refrescarLista(); return; }  // sesión caducada: la API responde 401 y sale
    setTimeout(conectarTiempoReal, esperaReconexion);
    esperaReconexion = Math.min(esperaReconexion * 2, REFRESCO_MS);
  };
}

function iniciarTiempoReal() {
  conectarTiempoReal();
  setInterval(refrescarLista, REFRESCO_MS);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refrescarPronto(); });
}
