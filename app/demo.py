"""Modo demo: cada visitante tiene su propio hotel ficticio, sin contraseña.

Solo se activa con MODO_DEMO=1. No es para un hotel de verdad: cualquiera entra
con cualquier perfil.

Cada demo es una carpeta temporal con su propio archivo SQLite y sus fotos. Los
datos de dos visitantes nunca están en la misma base, así que no hay ninguna
consulta que pueda mezclarlos. Una cookie con un código al azar dice qué demo
toca; no se guarda nada más del visitante. Se borra tras un rato sin uso.

La lista de demos vive en la memoria: hace falta una sola instancia, y al
reiniciar el servidor se pierden todas.
"""

import asyncio
import hashlib
import io
import re
import secrets
import shutil
import tempfile
import threading
import time
from collections import deque
from datetime import timedelta
from functools import lru_cache
from http.cookies import CookieError, SimpleCookie
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from PIL import Image
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.auth import create_access_token, poner_sesion
from app.csp import MARCA_DEMO
from app.database import demo_actual
from app.fechas import ahora_utc
from app.migrar import migrar
from app.models.models import (
    CambioEstado, ComentarioInterno, EstadoEnum, Habitacion, Incidencia, OrigenEnum,
    PrioridadEnum, RolEnum, TipoEnum, TipoLimpiezaEnum, TipoSolicitudEnum, Usuario,
)

COOKIE = "demo_hotel"
MINUTOS = 30
MAX_DEMOS = 200
MAX_NUEVAS_POR_MINUTO = 30
MAX_PAGINAS = 512  # de 4 KB: 2 MB por demo
MAX_FOTOS = 15
MAX_CUERPO = 64 * 1024
MAX_CUERPO_FOTO = 11 * 1024 * 1024
HABITACION_HUESPED = "204"
PWA = Path(__file__).resolve().parent.parent / "pwa"

# No tienen sentido en la demo (contraseñas) o usan cuentas externas
CERRADAS = (
    "/api/auth/login", "/api/perfil/", "/api/notificaciones/", "/api/fotos/sistema/",
    "/docs", "/redoc", "/openapi.json", "/sw.js", "/firebase-messaging-sw.js",
)


class DemoLlena(Exception):
    pass


def _motor(archivo: Path):
    motor = create_engine(
        f"sqlite:///{archivo.as_posix()}", connect_args={"check_same_thread": False}, poolclass=NullPool
    )

    @event.listens_for(motor, "connect")
    def _limitar(conexion, _):
        conexion.execute(f"PRAGMA max_page_count = {MAX_PAGINAS}")

    return motor


class Demo:
    def __init__(self, carpeta: Path, ahora: float):
        self.id = secrets.token_urlsafe(24)
        self.invitacion = secrets.token_urlsafe(12)  # va en los QR: abre esta demo en otro móvil
        self.carpeta = carpeta
        self.ultimo_uso = ahora
        self.sesiones = sessionmaker(autocommit=False, autoflush=False, bind=_motor(carpeta / "hotel.db"))


class Registro:
    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self.raiz = Path(tempfile.mkdtemp(prefix="hotel-demo-"))
        self.demos: dict[str, Demo] = {}
        self.creadas = deque()
        self.cerrojo = threading.Lock()
        self.plantilla = self.raiz / "plantilla.db"
        migrar(_motor(self.plantilla))

    def _caducada(self, demo: Demo) -> bool:
        return self.reloj() - demo.ultimo_uso >= MINUTOS * 60

    def quedan(self, demo: Demo) -> int:
        return max(0, int(MINUTOS * 60 - (self.reloj() - demo.ultimo_uso)))

    def buscar(self, id_: str | None) -> Demo | None:
        demo = self.demos.get(id_) if id_ else None
        return None if demo is None or self._caducada(demo) else demo

    def por_invitacion(self, invitacion: str) -> Demo | None:
        for demo in list(self.demos.values()):
            if secrets.compare_digest(demo.invitacion.encode(), invitacion.encode()):
                return self.buscar(demo.id)
        return None

    def nueva(self, idioma: str = "es") -> Demo:
        self.limpiar()
        with self.cerrojo:
            ahora = self.reloj()
            while self.creadas and ahora - self.creadas[0] >= 60:
                self.creadas.popleft()
            if len(self.demos) >= MAX_DEMOS or len(self.creadas) >= MAX_NUEVAS_POR_MINUTO:
                raise DemoLlena
            self.creadas.append(ahora)
            carpeta = self.raiz / secrets.token_hex(12)
            carpeta.mkdir()
            shutil.copyfile(self.plantilla, carpeta / "hotel.db")
            demo = Demo(carpeta, ahora)
            _llenar(demo, idioma)
            self.demos[demo.id] = demo
            return demo

    def borrar(self, demo: Demo) -> None:
        self.demos.pop(demo.id, None)
        self.limpiar()

    def limpiar(self) -> None:
        """Olvida las caducadas y borra del disco toda carpeta que no sea de una demo viva."""
        with self.cerrojo:
            for demo in list(self.demos.values()):
                if self._caducada(demo):
                    self.demos.pop(demo.id, None)
            vivas = {demo.carpeta for demo in self.demos.values()}
            for carpeta in self.raiz.iterdir():
                if carpeta.is_dir() and carpeta not in vivas:
                    shutil.rmtree(carpeta, ignore_errors=True)  # si algo la usa, a la próxima


registro: Registro | None = None


def preparar() -> None:
    global registro
    registro = Registro()


async def limpiar_cada_minuto():
    while True:
        await asyncio.sleep(60)
        await asyncio.to_thread(registro.limpiar)


# ── Hotel de ejemplo ─────────────────────────────────────────────

# El hotel de ejemplo se escribe en el idioma de quien abre la demo (español: inglés, portugués)
EJEMPLO = {
    "La lámpara de la mesilla.": ("The bedside lamp.", "O abajur da mesa de cabeceira."),
    "Toallas": ("Towels", "Toalhas"),
    "Ya tienes toallas nuevas en la habitación.": ("You now have fresh towels in your room.", "Já há toalhas novas no seu quarto."),
    "Pedido el ventilador de repuesto.": ("Replacement fan ordered.", "Ventilador de reposição encomendado."),
    "Cambio de ropa de cama": ("Bed linen change", "Troca de roupa de cama"),
    "La cerradura se atasca al abrir.": ("The lock jams when opening.", "A fechadura emperra ao abrir."),
    "Gotea el grifo del lavabo": ("The washbasin tap is dripping", "A torneira da pia está pingando"),
    "Falta champú": ("There is no shampoo left", "Falta xampu"),
    "1ª planta": ("1st floor", "1º andar"),
    "2ª planta": ("2nd floor", "2º andar"),
}


def _llenar(demo: Demo, idioma: str) -> None:
    from app.routers.incidencias import guardar_con_codigo

    def _(texto):
        return EJEMPLO[texto][("en", "pt").index(idioma)] if idioma in ("en", "pt") else texto

    ahora = ahora_utc()
    with demo.sesiones() as db:
        # «!» no es un hash: con estos usuarios no se puede entrar por contraseña
        usuarios = [
            Usuario(nombre=n, username=n.lower(), password_hash="!", rol=r, planta=p, activo=True)
            for n, r, p in (
                ("Elena", RolEnum.admin, None),
                ("Luis", RolEnum.mantenimiento, None),
                ("Carmen", RolEnum.gobernanta, None),
                ("Marta", RolEnum.limpiadora, _("2ª planta")),
                ("Ana", RolEnum.limpiadora, _("1ª planta")),
            )
        ]
        for u in usuarios:  # de uno en uno: entrar_como() toma el primero de cada perfil
            db.add(u)
            db.flush()
        luis, carmen, marta, ana = usuarios[1:]
        db.add_all(
            Habitacion(numero=n, orden=i, token=secrets.token_urlsafe(8)[:10])
            for i, n in enumerate("101 102 103 104 201 202 203 204 205 301 302 303".split())
        )

        def incidencia(hace, habitacion, estado=EstadoEnum.recibido, autor=None, gestiona=None, **datos):
            creada = ahora - timedelta(minutes=hace)
            cambio = ahora - timedelta(minutes=hace * 0.4)
            inc = Incidencia(
                habitacion=habitacion, estado=estado, reporter_id=autor.id if autor else None,
                origen=OrigenEnum.staff if autor else OrigenEnum.huesped, creado_en=creada,
                actualizado_en=creada if estado == EstadoEnum.recibido else cambio, **datos,
            )
            if estado == EstadoEnum.resuelto:
                inc.resuelto_en = cambio
                inc.asignado_id = inc.asignado_id or gestiona.id
            guardar_con_codigo(db, inc)
            db.add(CambioEstado(
                incidencia_id=inc.id, usuario_id=inc.reporter_id, estado_nuevo=EstadoEnum.recibido,
                nota="Incidencia creada" if autor else "Solicitud de huésped", fecha=creada,
            ))
            if estado != EstadoEnum.recibido:
                db.add(CambioEstado(
                    incidencia_id=inc.id, usuario_id=gestiona.id, estado_anterior=EstadoEnum.recibido,
                    estado_nuevo=estado, fecha=cambio,
                ))
            return inc

        averia, limpieza = TipoSolicitudEnum.mantenimiento, TipoSolicitudEnum.limpieza
        incidencia(1500, "103", EstadoEnum.resuelto, ana, luis, tipo=TipoEnum.bombilla,
                   notas=_("La lámpara de la mesilla."))
        incidencia(1300, "202", EstadoEnum.resuelto, None, carmen, tipo_solicitud=limpieza,
                   tipo_limpieza=TipoLimpiezaEnum.toallas, descripcion=_("Toallas"), nombre_huesped="Paula",
                   asignado_id=marta.id, nota_cliente=_("Ya tienes toallas nuevas en la habitación."))
        aire = incidencia(190, "302", EstadoEnum.esperando_material, None, luis, tipo=TipoEnum.calefaccion,
                          tipo_solicitud=averia, descripcion="The air conditioning makes a loud noise",
                          idioma="en", nombre_huesped="James")
        db.add(ComentarioInterno(incidencia_id=aire.id, usuario_id=luis.id,
                                 texto=_("Pedido el ventilador de repuesto."), creado_en=ahora - timedelta(minutes=70)))
        incidencia(95, "201", EstadoEnum.asignado, None, carmen, tipo_solicitud=limpieza,
                   tipo_limpieza=TipoLimpiezaEnum.sabanas, descripcion=_("Cambio de ropa de cama"),
                   nombre_huesped="Irene", asignado_id=marta.id)
        incidencia(50, "104", EstadoEnum.en_curso, marta, luis, tipo=TipoEnum.puerta,
                   notas=_("La cerradura se atasca al abrir."))
        incidencia(22, "301", tipo_solicitud=averia, tipo=TipoEnum.fontaneria, nombre_huesped="Hugo",
                   descripcion=_("Gotea el grifo del lavabo"), prioridad=PrioridadEnum.urgente)
        incidencia(9, "102", tipo_solicitud=limpieza, tipo_limpieza=TipoLimpiezaEnum.amenities,
                   nombre_huesped="Laura", descripcion=_("Falta champú"))
        db.commit()


# ── Fotos: en la carpeta de la demo, no en Cloudinary ────────────

def guardar_foto(contenido: bytes) -> str:
    demo = _demo_o_401()
    if len(list(demo.carpeta.glob("foto-*.jpg"))) >= MAX_FOTOS:
        raise HTTPException(status_code=400, detail=f"La demo admite {MAX_FOTOS} fotos como máximo")
    nombre = f"foto-{secrets.token_hex(8)}.jpg"
    with Image.open(io.BytesIO(contenido), formats=("JPEG",)) as img:
        img.thumbnail((900, 900))
        img.save(demo.carpeta / nombre, "JPEG", quality=75)
    return f"/demo/foto/{nombre}"


# ── Quién es cada visitante ──────────────────────────────────────

def _id_de_cookie(scope) -> str | None:
    for nombre, valor in scope["headers"]:
        if nombre == b"cookie":
            try:
                galleta = SimpleCookie(valor.decode("latin-1")).get(COOKIE)
            except CookieError:
                continue
            if galleta:
                return galleta.value
    return None


def _rechazo(scope) -> JSONResponse | None:
    if scope["path"].startswith(CERRADAS):
        return JSONResponse({"detail": "No disponible en la demo"}, status_code=404)
    cabeceras = dict(scope["headers"])
    if b"transfer-encoding" in cabeceras:
        return JSONResponse({"detail": "Falta el tamaño"}, status_code=411)
    maximo = MAX_CUERPO_FOTO if "/fotos/" in scope["path"] else MAX_CUERPO
    if int(cabeceras.get(b"content-length") or 0) > maximo:
        return JSONResponse({"detail": "Demasiado grande para la demo"}, status_code=413)
    return None


class DemoMiddleware:
    """Pone en demo_actual la demo de quien pregunta. De ahí sale su base de datos."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        demo = registro.buscar(_id_de_cookie(scope))
        if scope["type"] == "http":
            rechazo = _rechazo(scope)
            if rechazo:
                return await rechazo(scope, receive, send)
            # Los GET no cuentan como uso: las listas se refrescan solas con la pestaña abierta
            if demo and scope["method"] not in ("GET", "HEAD"):
                demo.ultimo_uso = registro.reloj()
        marca = demo_actual.set(demo)
        try:
            await self.app(scope, receive, send)
        finally:
            demo_actual.reset(marca)


def _registro() -> Registro:
    assert registro is not None, "preparar() se llama al arrancar en modo demo"
    return registro


def _demo_o_401() -> Demo:
    demo = demo_actual.get()
    if demo is None:
        raise HTTPException(status_code=401, detail="Esta demo ha caducado")
    return demo


def _poner_cookie(respuesta: Response, request: Request, demo: Demo) -> None:
    # Dura más que la demo para poder decir «ha caducado» en vez de empezar sin más
    segura = "https" in (request.url.scheme, request.headers.get("x-forwarded-proto"))
    respuesta.set_cookie(COOKIE, demo.id, max_age=86400, httponly=True, samesite="lax", secure=segura)


def _estado(demo: Demo) -> dict:
    with demo.sesiones() as db:
        habitaciones = db.query(Habitacion).filter(Habitacion.activa == True).order_by(Habitacion.orden)  # noqa: E712
        hab = habitaciones.filter(Habitacion.numero == HABITACION_HUESPED).first() or habitaciones.first()
        token = hab.token if hab else None
    return {"activa": True, "quedan": _registro().quedan(demo), "huesped": token, "invitacion": demo.invitacion}


# ── Rutas ────────────────────────────────────────────────────────

router = APIRouter()


@router.get("/demo/estado")
def estado(request: Request):
    demo = demo_actual.get()
    return _estado(demo) if demo else {"activa": False, "caducada": COOKIE in request.cookies}


@router.post("/demo/nueva")
def nueva(request: Request, response: Response, idioma: str = "es"):
    anterior = demo_actual.get()
    if anterior:
        registro.borrar(anterior)
    try:
        demo = _registro().nueva(idioma)
    except DemoLlena:
        raise HTTPException(status_code=503, detail="Hay demasiadas demos abiertas. Prueba en unos minutos.")
    _poner_cookie(response, request, demo)
    return _estado(demo)


@router.post("/demo/sigo")
def sigo():
    """El visitante está tocando la pantalla. El tiempo ya lo ha renovado el middleware."""
    return _estado(_demo_o_401())


@router.post("/demo/perfil/{rol}")
def entrar_como(rol: RolEnum, request: Request, response: Response):
    with _demo_o_401().sesiones() as db:
        u = db.query(Usuario).filter(Usuario.rol == rol).order_by(Usuario.id).first()
        assert u is not None, "cada demo se crea con un usuario de cada perfil"
        if not u.activo:  # la han desactivado probando el panel de administración
            u.activo = True
            db.commit()
        token = create_access_token({"sub": str(u.id), "rol": u.rol})
        poner_sesion(response, request, token)
        return {
            "access_token": token,
            "usuario": {"id": u.id, "nombre": u.nombre, "username": u.username, "rol": u.rol, "planta": u.planta},
        }


@router.get("/demo/foto/{nombre}")
def foto(nombre: str):
    archivo = _demo_o_401().carpeta / nombre
    if not re.fullmatch(r"foto-[0-9a-f]{16}\.jpg", nombre) or not archivo.exists():
        raise HTTPException(status_code=404, detail="No encontrada")
    return FileResponse(archivo, headers={"Cache-Control": "private, no-store"})


SIN_CACHE = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex"}


@lru_cache
def _version() -> str:
    huella = hashlib.sha256()
    for archivo in sorted(PWA.rglob("*.*")):
        huella.update(archivo.read_bytes())
    return huella.hexdigest()[:10]


def _con_version(html: str) -> str:
    """Un CDN puede guardar los .js y .css horas aunque se pida que no: al cambiar, cambia su dirección."""
    return re.sub(r'(="/static/[^"?]+)"', rf'\1?v={_version()}"', html)


@lru_cache
def _html(nombre: str, extra: str) -> str:
    """La página de siempre, sin Firebase y con los cambios de la demo cargados al final."""
    html = (PWA / nombre).read_text(encoding="utf-8")
    html = re.sub(r'<script src="https://www\.gstatic\.com/firebasejs/[^"]+"></script>\s*', "", html)
    html = html.replace('<link rel="manifest" href="/manifest.json">', "")
    html = html.replace("</head>", f"<script>{MARCA_DEMO}</script>\n</head>", 1)
    return _con_version(html.replace("</body>", f'<script src="/static/demo/{extra}"></script>\n</body>', 1))


@router.get("/")
def portada():
    html = (PWA / "demo" / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(_con_version(html), headers=SIN_CACHE)


@router.get("/panel")
def panel():
    if demo_actual.get() is None:
        return RedirectResponse("/")
    return HTMLResponse(_html("index.html", "panel.js"), headers=SIN_CACHE)


@router.get("/h/{token}")
def huesped(request: Request, v: str = ""):
    """La página del huésped. Con ?v= (el QR) se abre la misma demo en otro dispositivo."""
    invitada = _registro().por_invitacion(v) if v else None
    if invitada is None and demo_actual.get() is None:
        return RedirectResponse("/")
    respuesta = HTMLResponse(_html("huesped.html", "huesped.js"), headers=SIN_CACHE)
    if invitada:
        _poner_cookie(respuesta, request, invitada)
    return respuesta
