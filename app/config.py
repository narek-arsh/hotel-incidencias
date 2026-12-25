"""Configuración leída del entorno (o de un archivo .env en la raíz del proyecto).

El resto de módulos toma los valores de aquí, así que el .env siempre está
cargado antes de que alguien necesite una variable.
"""

import os

from dotenv import load_dotenv

load_dotenv()


def _url_base_de_datos() -> str:
    # Sin DATABASE_URL arranca con SQLite en un archivo local: sirve para probarlo.
    # Para producción, usa PostgreSQL (postgresql://usuario:clave@host/base).
    url = os.environ.get("DATABASE_URL") or "sqlite:///./hotel_demo.db"
    for prefijo in ("postgresql://", "postgres://"):
        if url.startswith(prefijo):
            return "postgresql+pg8000://" + url[len(prefijo):]
    return url


DATABASE_URL = _url_base_de_datos()

# Demo pública sin contraseñas (app/demo.py). Nunca en un hotel de verdad.
MODO_DEMO = os.environ.get("MODO_DEMO", "").strip() == "1"

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY no está definida. Configúrala en las variables de entorno o en .env "
        "con un valor aleatorio largo (nunca la pongas en el código ni la subas a git)."
    )
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", 600))
