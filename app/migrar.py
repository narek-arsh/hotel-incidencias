"""Pone la base de datos al día con las migraciones de Alembic."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text

RAIZ = Path(__file__).resolve().parent.parent
REVISION_INICIAL = "0001"
TABLAS_POSTERIORES = {"peticiones_huesped", "intentos_acceso"}  # las crean migraciones siguientes
_CERROJO = 7204101  # número arbitrario: identifica «migrando» en PostgreSQL


def configuracion(conexion=None) -> Config:
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.set_main_option("script_location", str(RAIZ / "migraciones").replace("%", "%%"))
    if conexion is not None:
        cfg.attributes["connection"] = conexion
    return cfg


def _comprobar_base_anterior(inspector) -> None:
    """Una base creada antes de usar Alembic solo se adopta si está completa."""
    from app.models.models import Base

    tablas = set(inspector.get_table_names())
    faltan = []
    for tabla in Base.metadata.sorted_tables:
        if tabla.name in TABLAS_POSTERIORES:
            continue
        if tabla.name not in tablas:
            faltan.append(tabla.name)
            continue
        columnas = {c["name"] for c in inspector.get_columns(tabla.name)}
        faltan += [f"{tabla.name}.{c.name}" for c in tabla.columns if c.name not in columnas]
    if faltan:
        raise RuntimeError(
            "La base ya tiene tablas, pero no coinciden con la migración inicial. "
            "Falta: " + ", ".join(faltan)
        )


def migrar(engine: Engine) -> None:
    """Aplica las migraciones pendientes. Se puede llamar en cada arranque."""
    with engine.begin() as conexion:
        if conexion.dialect.name == "postgresql":
            # Si arrancan varias instancias a la vez, migra una y las demás esperan
            conexion.execute(text("SELECT pg_advisory_xact_lock(:n)"), {"n": _CERROJO})
        inspector = inspect(conexion)
        cfg = configuracion(conexion)
        if inspector.has_table("incidencias") and not inspector.has_table("alembic_version"):
            _comprobar_base_anterior(inspector)
            command.stamp(cfg, REVISION_INICIAL)
        command.upgrade(cfg, "head")
