"""Límite de peticiones de la página del huésped, guardado en la base de datos.

Al vivir en la base se mantiene al reiniciar y lo comparten todas las instancias.
Se cuenta por habitación, no por dirección IP: los huéspedes suelen salir por la
misma IP (la wifi del hotel), y así tampoco hay que guardar la de nadie.
"""

from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.fechas import ahora_utc
from app.models.models import PeticionHuesped

MAXIMO = 15
VENTANA = timedelta(minutes=10)


def comprobar_limite(db: Session, accion: str, habitacion_id: int) -> None:
    """Apunta la petición y lanza un 429 si la habitación ya ha agotado las suyas."""
    ahora = ahora_utc()
    db.query(PeticionHuesped).filter(PeticionHuesped.creado_en < ahora - VENTANA).delete(
        synchronize_session=False
    )
    # Primero se apunta y después se cuenta: si llegan dos a la vez a instancias
    # distintas, cada una ve la de la otra y nunca se supera el máximo.
    peticion = PeticionHuesped(accion=accion, habitacion_id=habitacion_id, creado_en=ahora)
    db.add(peticion)
    db.commit()

    usadas = db.query(PeticionHuesped).filter(
        PeticionHuesped.accion == accion,
        PeticionHuesped.habitacion_id == habitacion_id,
        PeticionHuesped.creado_en >= ahora - VENTANA,
    ).count()
    if usadas > MAXIMO:
        db.delete(peticion)  # las rechazadas no alargan la espera
        db.commit()
        raise HTTPException(status_code=429, detail="Demasiadas solicitudes. Inténtalo de nuevo en unos minutos.")
