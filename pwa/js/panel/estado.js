// Estado de la pantalla y textos fijos
let token = localStorage.getItem("hotel_token");
let usuario = JSON.parse(localStorage.getItem("hotel_user") || "null");
let tipoSel = null;
let fotosNuevas = [];
let filtroSel = "todos";
let cache = [];
let habitacionesCache = [];

const ESTADOS = { recibido: "Recibido", asignado: "Asignado", en_curso: "En curso", esperando_material: "Esperando material", resuelto: "Resuelto" };
const TIPOS = { bombilla:"Cambio de bombilla", puerta:"Puerta / cerradura", fontaneria:"Fontanería", calefaccion:"Calefacción / Aire", mueble:"Mobiliario", otro:"Otro" };
const TIPOS_LIMPIEZA = { toallas:"🧺 Toallas", sabanas:"🛏️ Cambio de ropa de cama", amenities:"🧴 Amenities", limpieza_general:"🧹 Limpieza general", otro:"❓ Otra necesidad" };
const ROL_LABELS = { admin: "Administrador", limpiadora: "Limpiadora", mantenimiento: "Mantenimiento", gobernanta: "Gobernanta" };
