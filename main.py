from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from app.config import MODO_DEMO
from app.database import SessionLocal, engine
from app.routers import auth, incidencias, admin, websocket, fotos, perfil, notificaciones, huesped
from app.auth import hash_password
from app.csp import cabeceras_de_seguridad
from app.latido import latir
from app.migrar import migrar
from app.models.models import Usuario, RolEnum
from app.notifications import init_firebase
from sqlalchemy.exc import IntegrityError, OperationalError
from contextlib import asynccontextmanager
import asyncio
import os
import secrets


def crear_admin_inicial():
    """La primera vez crea el usuario admin y muestra su contraseña en la consola."""
    db = SessionLocal()
    try:
        if db.query(Usuario).filter(Usuario.rol == RolEnum.admin).first():
            return
        password_inicial = secrets.token_urlsafe(9)
        db.add(Usuario(
            nombre="Administrador",
            username="admin",
            password_hash=hash_password(password_inicial),
            rol=RolEnum.admin,
            activo=True,
        ))
        try:
            db.commit()
        except IntegrityError:  # otra instancia que arrancaba a la vez lo ha creado antes
            return
        print(f"Admin creado: admin / {password_inicial}  <-- cámbiala en tu primer login y no la reutilices", flush=True)
    finally:
        db.close()


@asynccontextmanager
async def al_arrancar(_app: FastAPI):
    if MODO_DEMO:
        demo.preparar()
        tareas = [demo.limpiar_cada_minuto(), latir()]
    else:
        migrar(engine)
        init_firebase()
        crear_admin_inicial()
        tareas = [latir()]
    en_marcha = [asyncio.create_task(t) for t in tareas]
    yield
    for tarea in en_marcha:
        tarea.cancel()


app = FastAPI(title="Hotel Demo", version="2.0.0", docs_url="/docs", lifespan=al_arrancar)

# Orígenes permitidos: por defecto solo la propia app en local. Al desplegarla,
# pon tu dominio en la variable de entorno ALLOWED_ORIGINS, separados por comas,
# sin tocar código:
# ALLOWED_ORIGINS=https://hotel.ejemplo.com,https://reservas.ejemplo.com
ALLOWED_ORIGINS = [
    o.strip() for o in os.environ.get(
        "ALLOWED_ORIGINS",
        "http://localhost:8000"
    ).split(",") if o.strip()
]

app.middleware("http")(cabeceras_de_seguridad)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if MODO_DEMO:
    from app import demo

    app.add_middleware(demo.DemoMiddleware)
    app.include_router(demo.router)  # la primera: sus páginas sustituyen a / y /h/{token}

    @app.exception_handler(OperationalError)
    async def demo_llena(_request, error):
        if "full" not in str(error.orig):
            raise error
        return JSONResponse({"detail": "Esta demo ya no admite más datos. Empieza de cero."}, status_code=507)

app.include_router(auth.router)
app.include_router(incidencias.router)
app.include_router(admin.router)
app.include_router(websocket.router)
app.include_router(fotos.router)
app.include_router(perfil.router)
app.include_router(notificaciones.router)
app.include_router(huesped.router)

PWA_DIR = os.path.join(os.path.dirname(__file__), "pwa")
if os.path.exists(PWA_DIR):
    class EstaticosAlDia(StaticFiles):
        """El navegador pregunta siempre si han cambiado: al desplegar no se mezclan versiones."""

        def file_response(self, *args, **kwargs):
            respuesta = super().file_response(*args, **kwargs)
            respuesta.headers["Cache-Control"] = "no-cache"
            return respuesta

    app.mount("/static", EstaticosAlDia(directory=PWA_DIR), name="static")

    @app.get("/manifest.json")
    def manifest(): return FileResponse(os.path.join(PWA_DIR, "manifest.json"))

    @app.get("/sw.js")
    def sw(): return FileResponse(os.path.join(PWA_DIR, "sw.js"))

    @app.get("/firebase-messaging-sw.js")
    def fcm_sw(): return FileResponse(os.path.join(PWA_DIR, "firebase-messaging-sw.js"))

    @app.get("/icon-192.png")
    def icon192(): return FileResponse(os.path.join(PWA_DIR, "icon-192.png"))

    @app.get("/icon-512.png")
    def icon512(): return FileResponse(os.path.join(PWA_DIR, "icon-512.png"))

    @app.get("/logo-login.png")
    def logo_login(): return FileResponse(os.path.join(PWA_DIR, "logo-login.png"))

    @app.get("/h/{token}", response_class=FileResponse)
    def huesped_page(token: str): return FileResponse(os.path.join(PWA_DIR, "huesped.html"))

    @app.get("/")
    def pwa(): return FileResponse(os.path.join(PWA_DIR, "index.html"))
else:
    @app.get("/")
    def root(): return {"status": "ok", "app": "Hotel Demo v2"}
