from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.models import Usuario
from app.config import ACCESS_TOKEN_EXPIRE_MINUTES, ALGORITHM, SECRET_KEY
from urllib.parse import urlsplit
from starlette.requests import HTTPConnection
from starlette.responses import Response
import bcrypt
import jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

# La web guarda la sesión en una cookie HttpOnly: el código de la página no puede leerla
COOKIE_SESION = "hotel_sesion"


def poner_sesion(respuesta: Response, conexion: HTTPConnection, token: str) -> None:
    segura = "https" in (conexion.url.scheme, conexion.headers.get("x-forwarded-proto"))
    respuesta.set_cookie(COOKIE_SESION, token, max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
                         httponly=True, samesite="strict", secure=segura)


def mismo_origen(conexion: HTTPConnection) -> bool:
    """El navegador dice desde qué web se pide; con la cookie solo vale la nuestra."""
    origen = conexion.headers.get("origin")
    return origen is None or urlsplit(origen).netloc == conexion.headers.get("host")


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


HASH_FALSO = hash_password("usuario que no existe")


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> Usuario:
    """Vale la cabecera Authorization (clientes de la API) o, si no la hay, la cookie de la web."""
    if token is None:
        token = request.cookies.get(COOKIE_SESION)
        if token and request.method not in ("GET", "HEAD") and not mismo_origen(request):
            raise HTTPException(status_code=403, detail="Origen no permitido")
    return usuario_de_token(token or "", db)


def usuario_de_token(token: str, db: Session) -> Usuario:
    exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise exc
    except jwt.PyJWTError:
        raise exc

    user = db.query(Usuario).filter(
        Usuario.id == int(user_id),
        Usuario.activo == True
    ).first()
    if user is None:
        raise exc
    return user


def require_rol(*roles):
    def checker(current_user: Usuario = Depends(get_current_user)):
        if current_user.rol not in roles:
            raise HTTPException(status_code=403, detail="Sin permisos")
        return current_user
    return checker
