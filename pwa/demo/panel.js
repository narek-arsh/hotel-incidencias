// Cambios del panel en modo demo. Se carga el último y sustituye funciones ya definidas.

document.head.insertAdjacentHTML("beforeend", `<style>
  #sheet-perfil .field, #sheet-perfil .btn, #sheet-perfil .section-label ~ .section-label,
  [data-click="abrirResetUsuario"], .topbar-action[data-click="logout"] { display: none !important; }
</style>`);
document.getElementById("nu-password").closest(".field").style.display = "none";

// Salir, o una sesión que ya no vale, devuelve a la portada de la demo
window.logout = () => parent.postMessage("demo:salir", location.origin);

// El QR lleva la invitación: al escanearlo, el móvil abre esta misma demo
window.enlaceHuesped = tok => `${API}/h/${tok}?v=${encodeURIComponent(localStorage.getItem("demo_invitacion") || "")}`;

window.actualizarEstadoNotif = () => {
  document.getElementById("notif-status").textContent = tr("Desactivadas en la demo");
};

window.traducirTexto = (_texto, id) => {
  const el = document.getElementById(id);
  el.style.display = "block";
  el.textContent = tr("En la demo no se envían textos al traductor externo.");
};

const abrirVentana = window.openSheet;
window.openSheet = id => {
  // En la demo no se entra con contraseña, pero la API la exige al crear un usuario
  if (id === "sheet-nuevo-usuario") document.getElementById("nu-password").value = "sin-uso-en-demo";
  abrirVentana(id);
};
