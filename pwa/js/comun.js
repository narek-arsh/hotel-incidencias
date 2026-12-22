// Común a las dos páginas (panel del personal y huésped). Se carga la primera.

const API = location.origin;  // la API y la web salen del mismo servidor

// El backend guarda fechas en UTC pero las serializa sin indicar la zona
// (sin 'Z' ni offset). Si se le pasan tal cual a `new Date()`, el navegador
// las interpreta como hora LOCAL, no UTC, desplazando todo por el offset
// horario del usuario (p.ej. 2h en verano en España). Forzamos 'Z' cuando
// no trae ya información de zona horaria, para que se lean como UTC real.
function parseUTC(s) {
  if (!s) return null;
  if (!/Z|[+-]\d{2}:\d{2}$/.test(s)) s = s + "Z";
  return new Date(s);
}

// Todo texto escrito por una persona pasa por aquí antes de ir a innerHTML.
// Si no, un huésped podría meter HTML o código en la pantalla del personal.
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
