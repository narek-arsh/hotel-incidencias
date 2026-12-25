// Estado de la pantalla y textos fijos
recogerTextos();
traducirPagina();

// La sesión va en una cookie que este código no puede leer. Se borra el pase que guardaban versiones anteriores.
localStorage.removeItem("hotel_token");
let usuario = JSON.parse(localStorage.getItem("hotel_user") || "null");
let tipoSel = null;
let fotosNuevas = [];
let filtroSel = "todos";
let cache = [];
let habitacionesCache = [];

const ESTADOS = { recibido: tr("Recibido"), asignado: tr("Asignado"), en_curso: tr("En curso"), esperando_material: tr("Esperando material"), resuelto: tr("Resuelto") };
const TIPOS = { bombilla:tr("Cambio de bombilla"), puerta:tr("Puerta / cerradura"), fontaneria:tr("Fontanería"), calefaccion:tr("Calefacción / Aire"), mueble:tr("Mobiliario"), otro:tr("Otro") };
const TIPOS_LIMPIEZA = { toallas:tr("🧺 Toallas"), sabanas:tr("🛏️ Cambio de ropa de cama"), amenities:tr("🧴 Amenities"), limpieza_general:tr("🧹 Limpieza general"), otro:tr("❓ Otra necesidad") };
const ROL_LABELS = { admin: tr("Administrador"), limpiadora: tr("Limpiadora"), mantenimiento: tr("Mantenimiento"), gobernanta: tr("Gobernanta") };
