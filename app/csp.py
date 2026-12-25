"""Política de contenido (CSP): qué puede cargar y ejecutar cada página.

Frena el código que alguien consiga colar en una pantalla: solo se ejecutan los archivos de la
propia app y de los servicios de la lista, nunca el que venga escrito dentro del HTML.
"""
import base64
import hashlib

# La única línea de código dentro del HTML: la añade la demo y se autoriza por su huella
MARCA_DEMO = "window.MODO_DEMO = true;"
_HUELLA = base64.b64encode(hashlib.sha256(MARCA_DEMO.encode()).digest()).decode()

CSP = "; ".join((
    "default-src 'self'",
    f"script-src 'self' 'sha256-{_HUELLA}' https://www.gstatic.com https://cdnjs.cloudflare.com",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
    "font-src 'self' https://fonts.gstatic.com",
    "img-src 'self' data: blob: https://res.cloudinary.com",
    "connect-src 'self' https://api.mymemory.translated.net https://*.googleapis.com",
    "object-src 'none'",
    "base-uri 'none'",
    "form-action 'self'",
    "frame-ancestors 'self'",
))


async def cabeceras_de_seguridad(request, llamar):
    respuesta = await llamar(request)
    if request.url.path not in ("/docs", "/redoc"):  # la documentación automática carga de fuera
        respuesta.headers["Content-Security-Policy"] = CSP
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
    return respuesta
