"""Preparación común de las pruebas. Sin ningún dato real.

Usan una base nueva que se borra al terminar: SQLite en una carpeta temporal o,
si se define TEST_DATABASE_URL, una base recién creada en ese servidor PostgreSQL
(la que indica la dirección solo sirve para conectarse; no se toca).
"""

import atexit
import os
import shutil
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

RAIZ = Path(__file__).resolve().parent.parent
SERVIDOR = os.environ.get("TEST_DATABASE_URL")
_TMP = tempfile.mkdtemp()
_creadas = []


def _orden(sql):
    url = make_url(SERVIDOR).set(drivername="postgresql+pg8000")
    motor = create_engine(url, isolation_level="AUTOCOMMIT")
    with motor.connect() as conexion:
        conexion.execute(text(sql))
    motor.dispose()


def nueva_base() -> str:
    """Crea una base vacía y devuelve su dirección."""
    nombre = "prueba_" + uuid.uuid4().hex[:12]
    if not SERVIDOR:
        return "sqlite:///" + os.path.join(_TMP, nombre + ".db").replace("\\", "/")
    _orden(f'CREATE DATABASE "{nombre}"')
    _creadas.append(nombre)
    url = make_url(SERVIDOR).set(drivername="postgresql+pg8000", database=nombre)
    return url.render_as_string(hide_password=False)


@atexit.register
def _limpiar():
    if "app.database" in sys.modules:
        sys.modules["app.database"].engine.dispose()
    for nombre in _creadas:
        _orden(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)')
    shutil.rmtree(_TMP, ignore_errors=True)


os.environ["DATABASE_URL"] = nueva_base()
os.environ["SECRET_KEY"] = "clave-de-prueba-larga-0123456789-abcdef"
os.environ["FIREBASE_CREDENTIALS_JSON"] = ""  # vacía: que un .env local no active las notificaciones
sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402
from app.auth import hash_password  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.migrar import migrar  # noqa: E402
from app.models.models import IntentoAcceso, PeticionHuesped, RolEnum, Usuario  # noqa: E402

migrar(engine)

CLAVE = "clave-de-prueba"
client = TestClient(main.app)


def crear_usuario(username, rol, nombre=None):
    db = SessionLocal()
    try:
        if not db.query(Usuario).filter(Usuario.username == username).first():
            db.add(
                Usuario(
                    nombre=nombre or username.capitalize(),
                    username=username,
                    password_hash=hash_password(CLAVE),
                    rol=rol,
                    activo=True,
                )
            )
            db.commit()
        return db.query(Usuario).filter(Usuario.username == username).first().id
    finally:
        db.close()


def entrar(username, password=CLAVE):
    r = client.post("/api/auth/login", data={"username": username, "password": password})
    return r


def cabecera(username):
    token = entrar(username).json()["access_token"]
    client.cookies.clear()  # las pruebas de la API van solo con la cabecera
    return {"Authorization": "Bearer " + token}


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        crear_usuario("jefa", RolEnum.admin)
        crear_usuario("mante", RolEnum.mantenimiento)
        crear_usuario("gober", RolEnum.gobernanta)
        cls.id_limpiadora = crear_usuario("limpia", RolEnum.limpiadora)
        cls.admin = cabecera("jefa")
        cls.mante = cabecera("mante")
        cls.gober = cabecera("gober")
        cls.limpia = cabecera("limpia")

    def setUp(self):
        client.cookies.clear()  # ninguna sesión heredada de otra prueba
        db = SessionLocal()
        db.query(PeticionHuesped).delete()
        db.query(IntentoAcceso).delete()
        db.commit()
        db.close()

    def crear_habitacion(self, numero):
        r = client.post("/api/admin/habitaciones", json={"numero": numero}, headers=self.admin)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def solicitud_huesped(self, token, **datos):
        r = client.post(f"/h/{token}", json=datos)
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()
