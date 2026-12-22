"""Aviso periódico a un servicio de vigilancia (Healthchecks o similar).

Si la aplicación o la base de datos dejan de responder, los avisos paran y el
servicio alerta. Sin HEALTHCHECK_URL no se envía nada.
"""

import asyncio
import os
import urllib.request

from sqlalchemy import text

from app.database import engine

CADA_SEGUNDOS = 300


def enviar_latido(url: str) -> bool:
    """Avisa solo si la base de datos responde. Nunca lanza: vigilar no debe tumbar la app."""
    try:
        with engine.connect() as conexion:
            conexion.execute(text("SELECT 1"))
        urllib.request.urlopen(url, timeout=10).close()
        return True
    except Exception as e:
        # Solo el tipo de error: el mensaje podría llevar la dirección, que es privada
        print(f"[latido] No enviado: {type(e).__name__}")
        return False


async def latir():
    url = os.environ.get("HEALTHCHECK_URL", "").strip()
    while url:
        await asyncio.to_thread(enviar_latido, url)
        await asyncio.sleep(CADA_SEGUNDOS)
