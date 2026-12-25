"""Fotos que suben huéspedes y personal: comprobarlas antes de guardarlas.

El tipo que declara el navegador se puede falsear, así que no sirve de nada
mirarlo. Se abre el archivo como imagen y se guarda una copia nueva hecha solo
con sus píxeles: cualquier cosa añadida (código, un archivo pegado al final, la
ubicación GPS de la foto) se queda fuera.
"""

import io

import cloudinary.uploader
from fastapi import HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from PIL import Image, ImageOps

from app.config import MODO_DEMO

FORMATOS = ("JPEG", "PNG", "WEBP")  # sin SVG: es texto y puede llevar código
MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELES = 60_000_000  # un archivo pequeño puede ocupar gigas al abrirlo
MAX_LADO = 1600


def _copia_limpia(contenido: bytes) -> bytes:
    with Image.open(io.BytesIO(contenido), formats=FORMATOS) as img:
        if img.width * img.height > MAX_PIXELES:
            raise ValueError("demasiados píxeles")
        img.draft("RGB", (MAX_LADO, MAX_LADO))
        img = (ImageOps.exif_transpose(img) or img).convert("RGB")  # la endereza antes de perder ese dato
        img.thumbnail((MAX_LADO, MAX_LADO))
        # Lienzo nuevo: no arrastra metadatos del original
        limpia = Image.new("RGB", img.size)
        limpia.paste(img)
    salida = io.BytesIO()
    limpia.save(salida, "JPEG", quality=85)
    return salida.getvalue()


async def leer_foto(file: UploadFile) -> bytes:
    contenido = await file.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="La foto no puede pasar de 10 MB")
    try:
        return await run_in_threadpool(_copia_limpia, contenido)
    except Exception:  # Pillow lanza errores muy variados con archivos rotos o manipulados
        raise HTTPException(status_code=400, detail="El archivo no es una foto válida (JPG, PNG o WebP)")


async def guardar_foto(contenido: bytes, incidencia_id: int) -> str:
    """Sube la foto ya limpia a Cloudinary y devuelve su dirección."""
    if MODO_DEMO:
        from app.demo import guardar_foto as guardar_en_demo
        return await run_in_threadpool(guardar_en_demo, contenido)
    try:
        resultado = await run_in_threadpool(
            cloudinary.uploader.upload,
            contenido,
            folder=f"hotel/{incidencia_id}",
            transformation=[{"width": 1200, "crop": "limit", "quality": "auto:good"}],
        )
    except Exception as e:
        print(f"[fotos] Cloudinary ha fallado: {type(e).__name__} - {e}")
        raise HTTPException(status_code=502, detail="No se ha podido guardar la foto. Inténtalo de nuevo.")
    return resultado["secure_url"]
