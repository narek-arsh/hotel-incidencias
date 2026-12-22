// Cambios de la página del huésped en modo demo.

window.traducirSimple = async texto => texto;  // sin traductor externo

// Con el personal al lado, el huésped ve los cambios sin tener que volver a entrar
let ultimaLista = "";
setInterval(async () => {
  if (document.hidden || !document.getElementById("stepMis").classList.contains("active")) return;
  try {
    const r = await fetch(`${API}/h/${token}/mis-solicitudes?dispositivo_id=${encodeURIComponent(deviceId)}`);
    if (!r.ok) return;
    const html = (await Promise.all((await r.json()).map(renderMiSolicitud))).join("");
    if (html && html !== ultimaLista) document.getElementById("mis-solicitudes-lista").innerHTML = html;
    ultimaLista = html;
  } catch {}
}, 3000);
