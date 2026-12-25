from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from app.database import get_db
from app.models.models import Usuario
from app.acceso import apuntar_intento, olvidar_intentos
from app.auth import (
    COOKIE_SESION, HASH_FALSO, create_access_token, get_current_user, poner_sesion, verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    usuario: dict


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    identificador = form_data.username.strip().lower()
    apuntar_intento(db, identificador)

    user = db.query(Usuario).filter(
        func.lower(Usuario.username) == identificador,
        Usuario.activo == True
    ).first()

    # Con un usuario que no existe se tarda lo mismo, para no delatar cuáles existen
    correcta = verify_password(form_data.password, user.password_hash if user else HASH_FALSO)
    if not user or not correcta:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )

    olvidar_intentos(db, identificador)
    token = create_access_token({"sub": str(user.id), "rol": user.rol})
    poner_sesion(response, request, token)

    return {
        "access_token": token,
        "token_type": "bearer",
        "usuario": {
            "id": user.id,
            "nombre": user.nombre,
            "username": user.username,
            "rol": user.rol,
            "planta": user.planta,
        },
    }


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE_SESION)


@router.get("/me")
def me(current_user: Usuario = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "nombre": current_user.nombre,
        "username": current_user.username,
        "rol": current_user.rol,
        "planta": current_user.planta,
    }
