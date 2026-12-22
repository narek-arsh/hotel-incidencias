from alembic import context

from app.database import Base, engine
from app.models import models  # noqa: F401  (registra las tablas en Base)


def _migrar(conexion):
    context.configure(
        connection=conexion,
        target_metadata=Base.metadata,
        render_as_batch=conexion.dialect.name == "sqlite",  # SQLite casi no admite ALTER TABLE
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("El modo --sql no está soportado: ejecuta las migraciones contra la base.")

conexion = context.config.attributes.get("connection")
if conexion is not None:  # llamada desde app/migrar.py
    _migrar(conexion)
else:  # orden «alembic» en la consola
    with engine.connect() as conexion:
        _migrar(conexion)
