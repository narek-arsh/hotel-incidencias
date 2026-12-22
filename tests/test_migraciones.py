"""Las migraciones crean el esquema, coinciden con los modelos y adoptan bases antiguas."""

import unittest

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from tests.base import nueva_base

from app.database import Base
from app.migrar import TABLAS_POSTERIORES, configuracion, migrar


class TestMigraciones(unittest.TestCase):
    def setUp(self):
        self.motor = create_engine(nueva_base())
        self.addCleanup(self.motor.dispose)

    def revision(self):
        with self.motor.connect() as conexion:
            return MigrationContext.configure(conexion).get_current_revision()

    def base_anterior(self):
        """Una base como las de antes de usar Alembic, con una habitación."""
        tablas = [t for t in Base.metadata.sorted_tables if t.name not in TABLAS_POSTERIORES]
        Base.metadata.create_all(self.motor, tables=tablas)
        with self.motor.begin() as conexion:
            conexion.execute(text("INSERT INTO habitaciones (numero) VALUES ('101')"))

    def test_base_vacia_queda_igual_que_los_modelos(self):
        migrar(self.motor)
        migrar(self.motor)  # repetirla en cada arranque no hace nada
        with self.motor.connect() as conexion:
            contexto = MigrationContext.configure(conexion, opts={"compare_type": True})
            self.assertEqual(compare_metadata(contexto, Base.metadata), [])

    def test_adopta_una_base_anterior_sin_perder_datos(self):
        self.base_anterior()
        migrar(self.motor)
        self.assertEqual(self.revision(), "0003")
        self.assertLessEqual(TABLAS_POSTERIORES, set(inspect(self.motor).get_table_names()))
        with self.motor.connect() as conexion:
            self.assertEqual(conexion.execute(text("SELECT numero FROM habitaciones")).scalar(), "101")

    def test_no_adopta_una_base_incompleta(self):
        self.base_anterior()
        with self.motor.begin() as conexion:
            conexion.execute(text("ALTER TABLE incidencias DROP COLUMN nota_cliente"))
        with self.assertRaisesRegex(RuntimeError, "incidencias.nota_cliente"):
            migrar(self.motor)
        self.assertFalse(inspect(self.motor).has_table("alembic_version"))

    def test_ida_y_vuelta(self):
        migrar(self.motor)
        with self.motor.begin() as conexion:
            command.downgrade(configuracion(conexion), "base")
        self.assertEqual(set(inspect(self.motor).get_table_names()) - {"alembic_version"}, set())
        migrar(self.motor)
        self.assertEqual(self.revision(), "0003")


if __name__ == "__main__":
    unittest.main()
