"""Freno a quien prueba contraseñas: 5 intentos fallidos y a esperar 15 minutos.

Se cuenta por usuario y en la base de datos, así que cambiar de IP o reiniciar el
servidor no sirve para saltárselo. Un acceso correcto borra la cuenta, y también
lo hace el administrador al ponerle a alguien una contraseña nueva.
"""

import hashlib
import hmac
import math
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import SECRET_KEY
from app.fechas import ahora_utc
from app.models.models import IntentoAcceso

MAXIMO = 5
ESPERA = timedelta(minutes=15)


def _clave(username: str) -> str:
    # Cifrado: a veces la gente escribe la contraseña en la casilla del usuario
    return hmac.new(SECRET_KEY.encode(), username.strip().lower().encode(), hashlib.sha256).hexdigest()


def apuntar_intento(db: Session, username: str) -> None:
    """Se llama antes de mirar la contraseña. Lanza un 429 si ya no quedan intentos."""
    ahora = ahora_utc()
    clave = _clave(username)
    db.query(IntentoAcceso).filter(IntentoAcceso.creado_en < ahora - ESPERA).delete(synchronize_session=False)
    # Primero se apunta y después se cuenta: lanzar muchos a la vez no cuela ninguno de más
    intento = IntentoAcceso(clave=clave, creado_en=ahora)
    db.add(intento)
    db.commit()

    fechas = [f for (f,) in db.query(IntentoAcceso.creado_en).filter(
        IntentoAcceso.clave == clave, IntentoAcceso.creado_en >= ahora - ESPERA
    ).order_by(IntentoAcceso.creado_en)]
    if len(fechas) > MAXIMO:
        db.delete(intento)  # los rechazados no alargan la espera
        db.commit()
        minutos = max(1, math.ceil((fechas[0] + ESPERA - ahora).total_seconds() / 60))
        raise HTTPException(
            status_code=429,
            detail=f"Demasiados intentos fallidos. Vuelve a probar en {minutos} min.",
        )


def olvidar_intentos(db: Session, username: str) -> None:
    db.query(IntentoAcceso).filter(IntentoAcceso.clave == _clave(username)).delete(synchronize_session=False)
    db.commit()
