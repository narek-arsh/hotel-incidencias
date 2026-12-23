// Idioma de las páginas. El español va escrito en el código y sirve de clave:
// tr("Cargando...") lo busca en TEXTOS (textos.js) y, si falta, lo deja en español.

const IDIOMAS = { es: "Español", en: "English", pt: "Português" };
const LOCALES = { es: "es-ES", en: "en-GB", pt: "pt-BR" };

// El elegido a mano o, si no hay, el del navegador. Quien no lea español ni portugués, inglés.
function idiomaInicial(clave = "hotel_idioma") {
  const elegido = localStorage.getItem(clave);
  if (elegido in IDIOMAS) return elegido;
  const navegador = (navigator.languages?.[0] || navigator.language || "es").slice(0, 2).toLowerCase();
  return navegador in IDIOMAS ? navegador : "en";
}

let IDIOMA = idiomaInicial();

function tr(texto, datos = {}, idioma = IDIOMA) {
  const traducido = idioma === "es" ? texto : TEXTOS[texto]?.[idioma === "en" ? 0 : 1] ?? texto;
  return traducido.replace(/\{(\w+)\}/g, (hueco, k) => datos[k] ?? hueco);
}

// Mensajes que llegan del servidor en español
function trServidor(texto, idioma = IDIOMA) {
  for (const [patron, clave] of [
    [/^Demasiados intentos fallidos\. Vuelve a probar en (\d+) min\.$/, "Demasiados intentos fallidos. Vuelve a probar en {n} min."],
    [/^📌 Asignada a (.+)$/, "📌 Asignada a {n}"],
    [/^La demo admite (\d+) fotos como máximo$/, "La demo admite {n} fotos como máximo"],
  ]) {
    const m = texto.match(patron);
    if (m) return tr(clave, { n: m[1] }, idioma);
  }
  return tr(texto, {}, idioma);
}
function trError(d, alternativa = "Error", idioma = IDIOMA) {
  return typeof d?.detail === "string" ? trServidor(d.detail, idioma) : tr(alternativa, {}, idioma);
}

// Textos fijos del HTML. Guarda el español para poder cambiar de idioma sin recargar.
const originales = [];
function recogerTextos() {
  const nodos = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (nodos.nextNode()) {
    const nodo = nodos.currentNode, es = nodo.data.trim().replace(/\s+/g, " ");
    if (es in TEXTOS) originales.push([v => { nodo.data = nodo.data.replace(/\S[\s\S]*\S|\S/, () => v); }, es]);
  }
  for (const atributo of ["placeholder", "title", "aria-label"])
    for (const el of document.querySelectorAll(`[${atributo}]`))
      if (el.getAttribute(atributo) in TEXTOS) originales.push([v => el.setAttribute(atributo, v), el.getAttribute(atributo)]);
}
function traducirPagina() {
  document.documentElement.lang = IDIOMA;
  for (const [poner, es] of originales) poner(tr(es));
  document.querySelectorAll("[data-idioma-boton]").forEach(b =>
    b.setAttribute("aria-pressed", b.dataset.idiomaBoton === IDIOMA));
}

function guardarIdioma(idioma) {
  localStorage.setItem("hotel_idioma", idioma);
  localStorage.removeItem("hotel_idioma_huesped");
}

// ── Traductor externo (MyMemory, gratuito y sin clave) ────────
// Detecta el idioma de origen: ni el huésped ni el personal escriben siempre en el de su pantalla.
// Devuelve null si no hay nada que traducir.
async function traducirFuera(texto, destino) {
  const r = await fetch(`https://api.mymemory.translated.net/get?q=${encodeURIComponent(texto)}&langpair=Autodetect|${destino}`);
  const d = await r.json();
  const traducido = String(d.responseStatus) === "200" ? d.responseData?.translatedText : null;
  return traducido && traducido !== texto ? traducido : null;
}
