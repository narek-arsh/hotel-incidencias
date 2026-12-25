"""Pruebas de la API: acceso y permisos, página del huésped y flujos de trabajo."""

import re
import unittest
from datetime import timedelta

from sqlalchemy.orm import sessionmaker

from tests.base import CLAVE, RAIZ, Base, cabecera, client, crear_usuario, engine, entrar

from app import limite
from app.models.models import (
    CambioEstado, ComentarioInterno, FotoIncidencia, Incidencia, PeticionHuesped, RolEnum
)


class TestAcceso(Base):
    def test_login(self):
        self.assertEqual(entrar("jefa").status_code, 200)
        self.assertEqual(entrar("jefa", "otra").status_code, 401)
        self.assertEqual(entrar("nadie").status_code, 401)

    def test_sin_token_no_hay_acceso(self):
        self.assertEqual(client.get("/api/incidencias/").status_code, 401)

    def test_solo_admin_crea_usuarios(self):
        datos = {"nombre": "Nueva", "username": "nueva", "password": "abcdef", "rol": "limpiadora"}
        self.assertEqual(client.post("/api/admin/usuarios", json=datos, headers=self.limpia).status_code, 403)
        r = client.post("/api/admin/usuarios", json=datos, headers=self.admin)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(client.post("/api/admin/usuarios", json=datos, headers=self.admin).status_code, 400)

    def test_cambiar_password(self):
        crear_usuario("cambia", RolEnum.limpiadora)
        h = cabecera("cambia")
        malo = {"password_actual": "no", "password_nuevo": "nueva-clave"}
        self.assertEqual(client.post("/api/perfil/cambiar-password", json=malo, headers=h).status_code, 400)
        corto = {"password_actual": CLAVE, "password_nuevo": "123"}
        self.assertEqual(client.post("/api/perfil/cambiar-password", json=corto, headers=h).status_code, 400)
        bueno = {"password_actual": CLAVE, "password_nuevo": "nueva-clave"}
        self.assertEqual(client.post("/api/perfil/cambiar-password", json=bueno, headers=h).status_code, 200)
        self.assertEqual(entrar("cambia", CLAVE).status_code, 401)
        self.assertEqual(entrar("cambia", "nueva-clave").status_code, 200)


class TestHuesped(Base):
    def test_enlace_de_habitacion(self):
        hab = self.crear_habitacion("H-101")
        self.assertTrue(hab["token"])
        r = client.get(f"/h/{hab['token']}/info")
        self.assertEqual(r.json(), {"habitacion": "H-101"})
        self.assertEqual(client.get("/h/token-falso/info").status_code, 404)
        self.assertEqual(client.post("/h/token-falso", json={"tipo_solicitud": "limpieza"}).status_code, 404)

    def test_solicitud_de_limpieza_llega_a_la_gobernanta_y_no_a_mantenimiento(self):
        hab = self.crear_habitacion("H-102")
        creada = self.solicitud_huesped(
            hab["token"], tipo_solicitud="limpieza", tipo_limpieza="toallas", nombre_huesped="Ana"
        )
        self.assertRegex(creada["codigo"], r"^INC-\d{4}-\d{4}$")
        ids_gober = {i["id"] for i in client.get("/api/incidencias/", headers=self.gober).json()}
        ids_mante = {i["id"] for i in client.get("/api/incidencias/", headers=self.mante).json()}
        self.assertIn(creada["id"], ids_gober)
        self.assertNotIn(creada["id"], ids_mante)

    def test_limite_de_peticiones(self):
        hab = self.crear_habitacion("H-103")
        for _ in range(limite.MAXIMO):
            self.solicitud_huesped(hab["token"], tipo_solicitud="mantenimiento", tipo="bombilla")
        r = client.post(f"/h/{hab['token']}", json={"tipo_solicitud": "mantenimiento", "tipo": "bombilla"})
        self.assertEqual(r.status_code, 429)
        # El límite es por habitación: otra puede seguir pidiendo
        otra = self.crear_habitacion("H-104")
        self.solicitud_huesped(otra["token"], tipo_solicitud="mantenimiento", tipo="bombilla")

    def test_el_limite_lo_comparten_las_instancias_y_caduca(self):
        hab = self.crear_habitacion("H-105")
        # Otra instancia de la app: otra conexión a la misma base, sin nada en memoria común
        otra_instancia = sessionmaker(bind=engine)()
        self.addCleanup(otra_instancia.close)
        for _ in range(limite.MAXIMO):
            limite.comprobar_limite(otra_instancia, "crear_incidencia", hab["id"])
        datos = {"tipo_solicitud": "mantenimiento", "tipo": "bombilla"}
        self.assertEqual(client.post(f"/h/{hab['token']}", json=datos).status_code, 429)

        for p in otra_instancia.query(PeticionHuesped).all():
            p.creado_en -= limite.VENTANA + timedelta(seconds=1)
        otra_instancia.commit()
        self.assertEqual(client.post(f"/h/{hab['token']}", json=datos).status_code, 200)
        # y las caducadas se borran: la tabla no crece sin fin
        self.assertEqual(otra_instancia.query(PeticionHuesped).count(), 1)

    def test_textos_demasiado_largos(self):
        hab = self.crear_habitacion("H-106")
        datos = {"tipo_solicitud": "limpieza", "nombre_huesped": "x" * 101}
        self.assertEqual(client.post(f"/h/{hab['token']}", json=datos).status_code, 422)

    def test_nota_para_el_cliente(self):
        hab = self.crear_habitacion("H-107")
        creada = self.solicitud_huesped(
            hab["token"], tipo_solicitud="limpieza", tipo_limpieza="toallas", dispositivo_id="movil-1"
        )
        ruta = f"/api/incidencias/{creada['id']}"
        client.patch(ruta + "/asignar", json={"usuario_id": self.id_limpiadora}, headers=self.gober)
        # Estando «asignada» se puede escribir la nota sin cambiar el estado
        r = client.patch(
            ruta + "/estado", json={"estado": "asignado", "nota_cliente": "Van de camino"}, headers=self.gober
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["nota_cliente"], "Van de camino")
        # Un cambio que no la menciona no la borra
        client.patch(ruta + "/estado", json={"estado": "en_curso"}, headers=self.gober)
        mias = client.get(f"/h/{hab['token']}/mis-solicitudes", params={"dispositivo_id": "movil-1"}).json()
        self.assertEqual([m["nota_cliente"] for m in mias], ["Van de camino"])


class TestFlujos(Base):
    def averia(self, numero):
        hab = self.crear_habitacion(numero)
        return self.solicitud_huesped(hab["token"], tipo_solicitud="mantenimiento", tipo="fontaneria")["id"]

    def limpieza(self, numero):
        hab = self.crear_habitacion(numero)
        return self.solicitud_huesped(hab["token"], tipo_solicitud="limpieza", tipo_limpieza="sabanas")["id"]

    def estado(self, iid, estado, headers, **extra):
        return client.patch(f"/api/incidencias/{iid}/estado", json={"estado": estado, **extra}, headers=headers)

    def test_averia_la_resuelve_mantenimiento(self):
        iid = self.averia("F-201")
        self.assertEqual(self.estado(iid, "en_curso", self.mante).status_code, 200)
        r = self.estado(iid, "resuelto", self.mante, nota="Cambiado el grifo")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["estado"], "resuelto")
        self.assertEqual(r.json()["notas_mantenimiento"], "Cambiado el grifo")

    def test_la_gobernanta_no_toca_averias(self):
        iid = self.averia("F-202")
        self.assertEqual(self.estado(iid, "en_curso", self.gober).status_code, 403)

    def test_asignado_no_se_elige_a_mano(self):
        iid = self.averia("F-203")
        self.assertEqual(self.estado(iid, "asignado", self.admin).status_code, 400)

    def test_asignar_limpieza(self):
        iid = self.limpieza("F-204")
        r = client.patch(
            f"/api/incidencias/{iid}/asignar", json={"usuario_id": self.id_limpiadora}, headers=self.gober
        )
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["estado"], "asignado")
        # «Esperando material» no existe para limpieza; resolver sí lo puede hacer quien la tiene asignada
        self.assertEqual(self.estado(iid, "esperando_material", self.limpia).status_code, 400)
        self.assertEqual(self.estado(iid, "resuelto", self.limpia).status_code, 200)

    def test_no_se_asigna_una_averia(self):
        iid = self.averia("F-205")
        r = client.patch(
            f"/api/incidencias/{iid}/asignar", json={"usuario_id": self.id_limpiadora}, headers=self.admin
        )
        self.assertEqual(r.status_code, 400)

    def test_la_limpiadora_solo_ve_lo_suyo(self):
        iid = self.limpieza("F-206")
        ids = {i["id"] for i in client.get("/api/incidencias/", headers=self.limpia).json()}
        self.assertNotIn(iid, ids)
        self.assertEqual(client.get(f"/api/incidencias/{iid}", headers=self.limpia).status_code, 403)

    def test_incidencia_interna_de_tipo_otro_pide_descripcion(self):
        r = client.post("/api/incidencias/", json={"habitacion": "F-207", "tipo": "otro"}, headers=self.mante)
        self.assertEqual(r.status_code, 400)
        r = client.post(
            "/api/incidencias/", json={"habitacion": "F-207", "tipo": "bombilla"}, headers=self.mante
        )
        self.assertEqual(r.status_code, 200, r.text)

    def test_solo_admin_borra(self):
        iid = self.averia("F-208")
        self.assertEqual(client.delete(f"/api/incidencias/{iid}", headers=self.mante).status_code, 403)
        self.assertEqual(client.delete(f"/api/incidencias/{iid}", headers=self.admin).status_code, 200)
        self.assertEqual(client.get(f"/api/incidencias/{iid}", headers=self.admin).status_code, 404)

    def test_borrar_se_lleva_lo_relacionado_y_no_repite_codigos(self):
        primera, segunda = self.averia("F-209"), self.averia("F-210")
        client.post(f"/api/incidencias/{primera}/comentarios", json={"texto": "Hola"}, headers=self.mante)
        db = sessionmaker(bind=engine)()
        self.addCleanup(db.close)
        db.add(FotoIncidencia(incidencia_id=primera, url="https://res.cloudinary.com/pruebas/foto.jpg"))
        db.commit()
        self.assertEqual(client.delete(f"/api/incidencias/{primera}", headers=self.admin).status_code, 200)
        for modelo in (CambioEstado, ComentarioInterno, FotoIncidencia):
            huerfanas = db.query(modelo).filter(
                (modelo.incidencia_id == primera) | modelo.incidencia_id.is_(None)
            )
            self.assertEqual(huerfanas.count(), 0, modelo.__name__)
        self.averia("F-211")
        codigos = [c for (c,) in db.query(Incidencia.codigo)]
        self.assertEqual(len(codigos), len(set(codigos)))
        self.assertNotIn(None, codigos)
        self.assertTrue(db.get(Incidencia, segunda))


class TestRepositorioLimpio(unittest.TestCase):
    """Que no se cuele ningún dato real de un hotel o de un proyecto de Firebase."""

    def test_sin_claves_ni_direcciones_reales(self):
        patrones = [r"AIza[0-9A-Za-z_-]{20,}", r"\.up\.railway\.app", r"firebaseapp\.com/(?!__)[a-z]"]
        analizados = 0
        for ruta in RAIZ.rglob("*"):
            if ruta.suffix not in {".py", ".js", ".html", ".json", ".md", ".txt", ".yml", ".example"}:
                continue
            if any(p in ruta.parts for p in ("tests", ".git", "__pycache__")):
                continue
            texto = ruta.read_text(encoding="utf-8", errors="ignore")
            analizados += 1
            for patron in patrones:
                self.assertIsNone(re.search(patron, texto), f"{ruta.name}: {patron}")
        self.assertGreater(analizados, 10)


if __name__ == "__main__":
    unittest.main()
