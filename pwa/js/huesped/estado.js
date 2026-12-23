const token = location.pathname.split('/h/')[1]?.split('/')[0];
let habitacion = null;
let tipoSolSel = null;
let tipoMantSel = null;
let tipoLimpSel = null;
// El huésped puede leer en otro idioma que el personal: su elección se guarda aparte
let lang = localStorage.getItem('hotel_idioma_huesped');
if (!(lang in IDIOMAS)) lang = IDIOMA;
let fotosMant = [];
let fotosLimp = [];
let deviceId = null;
let perfilNombre = null;

