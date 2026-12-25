"""Sesión en cookie HttpOnly y política de contenido."""

import re
import unittest

from tests.base import RAIZ, Base, client, crear_usuario, entrar

from app.models.models import RolEnum

PWA = RAIZ / "pwa"


class TestSesionPorCookie(Base):
    def setUp(self):
        super().setUp()
        client.cookies.clear()
        self.addCleanup(client.cookies.clear)
        crear_usuario("jefa", RolEnum.admin)

    def test_la_cookie_no_la_puede_leer_la_pagina(self):
        cabecera = entrar("jefa").headers["set-cookie"].lower()
        for marca in ("hotel_sesion=", "httponly", "samesite=strict"):
            self.assertIn(marca, cabecera)

    def test_con_la_cookie_basta_y_al_salir_deja_de_valer(self):
        entrar("jefa")
        self.assertEqual(client.get("/api/auth/me").status_code, 200)
        client.post("/api/auth/logout")
        self.assertEqual(client.get("/api/auth/me").status_code, 401)

    def test_otra_web_no_puede_usar_la_cookie(self):
        entrar("jefa")
        datos = {"nombre": "Intrusa", "username": "intrusa", "password": "abcdef", "rol": "admin"}
        r = client.post("/api/admin/usuarios", json=datos, headers={"Origin": "https://otra.example"})
        self.assertEqual(r.status_code, 403)
        r = client.post("/api/admin/usuarios", json=datos, headers={"Origin": "http://testserver"})
        self.assertEqual(r.status_code, 200, r.text)


class TestPoliticaDeContenido(unittest.TestCase):
    def test_las_paginas_solo_ejecutan_archivos_permitidos(self):
        csp = client.get("/").headers["content-security-policy"]
        scripts = next(p for p in csp.split("; ") if p.startswith("script-src"))
        self.assertNotIn("unsafe", scripts)

    def test_cada_boton_llama_a_una_accion_que_existe(self):
        fuentes = [a.read_text(encoding="utf-8") for a in PWA.rglob("*") if a.suffix in (".js", ".html")]
        todo = "\n".join(fuentes)
        sueltos = "\n".join(f for f in fuentes if "const ACCIONES" not in f)
        self.assertIsNone(re.search(r"""\son(click|change|error|load|input)=["']""", sueltos))
        acciones = (PWA / "js" / "acciones.js").read_text(encoding="utf-8")
        permitidas = set(re.search(r"new Set\(`(.*?)`", acciones, re.S).group(1).split())
        usadas = set(re.findall(r'data-(?:click|change)="(\w+)"', todo))
        usadas |= set(re.findall(r'btnFn = mantView \? "(\w+)"', todo)) | {"verDetalleLimpiadora"}
        self.assertGreater(len(usadas), 40)
        self.assertEqual(usadas - permitidas, set())
        for nombre in permitidas:
            self.assertRegex(todo, rf"(function {nombre}\b|window\.{nombre} =)")


if __name__ == "__main__":
    unittest.main()
