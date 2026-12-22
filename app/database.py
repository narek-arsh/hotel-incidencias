from contextvars import ContextVar

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL, MODO_DEMO

_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# En modo demo, la demo del visitante que hace la petición (ver app/demo.py)
demo_actual = ContextVar("demo_actual", default=None)


def nueva_sesion():
    if not MODO_DEMO:
        return SessionLocal()
    demo = demo_actual.get()
    if demo is None:
        raise HTTPException(status_code=401, detail="Esta demo ha caducado")
    return demo.sesiones()


def get_db():
    db = nueva_sesion()
    try:
        yield db
    finally:
        db.close()
