"""El modo demo: aislamiento entre visitantes, caducidad, límites y uso en el navegador.

La demo se activa al arrancar, así que se prueba en un servidor aparte con MODO_DEMO=1.
"""

import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import unittest

import httpx

from tests.base import RAIZ, client
from tests.test_pantallas import abrir_navegador, expect, foto, sync_playwright

from app import demo


class ServidorDemo:
    def __enter__(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{puerto}"
        self.registro = tempfile.TemporaryFile()
        entorno = {**os.environ, "MODO_DEMO": "1", "PYTHONUTF8": "1", "HEALTHCHECK_URL": "",
                   "CLOUDINARY_CLOUD_NAME": "", "CLOUDINARY_API_KEY": "", "CLOUDINARY_API_SECRET": ""}
        self.proceso = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--port", str(puerto), "--log-level", "warning"],
            cwd=RAIZ, env=entorno, stdout=self.registro, stderr=subprocess.STDOUT,
        )
        limite = time.time() + 40
        while time.time() < limite and self.proceso.poll() is None:
            try:
                httpx.get(self.url + "/demo/estado")
                return self
            except httpx.TransportError:
                time.sleep(0.2)
        self.__exit__()
        raise RuntimeError("El servidor de la demo no arranca")

    def __exit__(self, *_):
        self.proceso.terminate()
        self.proceso.wait(15)
        self.registro.close()


class Visitante(httpx.Client):
    def __init__(self, url):
        super().__init__(base_url=url)
        r = self.post("/demo/nueva")
        assert r.status_code == 200, r.text
        self.demo = r.json()

    def como(self, rol):
        return {"Authorization": "Bearer " + self.post(f"/demo/perfil/{rol}").json()["access_token"]}

    def lista(self, rol="admin"):
        return self.get("/api/incidencias/", headers=self.como(rol)).json()

    def avisar(self, texto):
        r = self.post(f"/h/{self.demo['huesped']}", json={
            "tipo_solicitud": "mantenimiento", "tipo": "otro", "descripcion": texto, "dispositivo_id": "d1"})
        assert r.status_code == 200, r.text
        return r.json()


class TestApagada(unittest.TestCase):
    def test_sin_activarla_no_existe_ninguna_ruta_de_la_demo(self):
        self.assertEqual(client.post("/demo/nueva").status_code, 404)
        self.assertEqual(client.post("/demo/perfil/admin").status_code, 404)
        self.assertEqual(client.get("/panel").status_code, 404)
        self.assertIn("login-pass", client.get("/").text)


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.hora = 0.0
        self.registro = demo.Registro(reloj=lambda: self.hora)

    def test_caduca_a_los_30_minutos_sin_uso_y_se_borra_del_disco(self):
        d = self.registro.nueva()
        self.hora = 29 * 60
        self.assertIs(self.registro.buscar(d.id), d)
        d.ultimo_uso = self.hora
        self.hora = 58 * 60
        self.assertIs(self.registro.buscar(d.id), d)
        self.hora = 59 * 60
        self.assertIsNone(self.registro.buscar(d.id))
        self.assertIsNone(self.registro.por_invitacion(d.invitacion))
        self.registro.limpiar()
        self.assertFalse(d.carpeta.exists())

    def test_hay_un_maximo_de_demos_nuevas_por_minuto(self):
        for _ in range(demo.MAX_NUEVAS_POR_MINUTO):
            self.registro.nueva()
        with self.assertRaises(demo.DemoLlena):
            self.registro.nueva()
        self.hora = 61
        self.registro.nueva()


class TestDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = cls.enterClassContext(ServidorDemo())
        cls.url = cls.servidor.url
        cls.a, cls.b = Visitante(cls.url), Visitante(cls.url)

    def test_un_visitante_no_ve_nada_del_otro(self):
        aviso = self.a.avisar("secreto de A")
        self.assertIn("secreto de A", str(self.a.lista()))
        self.assertNotIn("secreto de A", str(self.b.lista()))
        # Ni con el token de sesión de A, ni con el enlace de huésped de A
        r = self.b.get("/api/incidencias/", headers=self.a.como("admin"))
        self.assertNotIn("secreto de A", r.text)
        self.assertEqual(self.b.get(f"/h/{self.a.demo['huesped']}/info").status_code, 404)
        # Ni sus fotos
        archivo = foto()
        r = self.a.post(f"/h/{self.a.demo['huesped']}/fotos/{aviso['id']}",
                        files={"file": (archivo["name"], archivo["buffer"], "image/jpeg")})
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.a.get(r.json()["url"]).headers["content-type"], "image/jpeg")
        self.assertEqual(self.b.get(r.json()["url"]).status_code, 404)

    def test_sin_demo_no_hay_acceso(self):
        nadie = httpx.Client(base_url=self.url)
        self.assertEqual(nadie.get("/api/incidencias/", headers=self.a.como("admin")).status_code, 401)
        self.assertEqual(nadie.post("/demo/perfil/admin").status_code, 401)
        self.assertEqual(nadie.get("/panel").headers["location"], "/")
        nadie.cookies.set("demo_hotel", "inventada")
        self.assertEqual(nadie.get("/demo/estado").json(), {"activa": False, "caducada": True})

    def test_cada_perfil_conserva_sus_permisos(self):
        self.assertEqual(self.a.get("/api/admin/usuarios", headers=self.a.como("mantenimiento")).status_code, 403)
        self.assertEqual({i["tipo_solicitud"] for i in self.a.lista("gobernanta")}, {"limpieza"})
        self.assertNotIn("limpieza", {i["tipo_solicitud"] for i in self.a.lista("mantenimiento")})
        self.assertTrue(self.a.lista("limpiadora"))

    def test_lo_que_no_va_en_la_demo_esta_cerrado(self):
        for ruta in ("/api/auth/login", "/api/perfil/cambiar-password", "/api/notificaciones/registrar-token"):
            self.assertEqual(self.a.post(ruta, json={}).status_code, 404, ruta)
        self.assertEqual(self.a.get("/api/fotos/sistema/uso-almacenamiento").status_code, 404)

    def test_no_se_puede_llenar_el_servidor(self):
        v = Visitante(self.url)
        grande = {"habitacion": "101", "tipo": "otro", "descripcion": "x" * 70_000}
        cab = v.como("mantenimiento")
        self.assertEqual(v.post("/api/incidencias/", json=grande, headers=cab).status_code, 413)
        grande["descripcion"] = "x" * 60_000
        codigos = [v.post("/api/incidencias/", json=grande, headers=cab).status_code for _ in range(45)]
        self.assertEqual(codigos[-1], 507)
        self.assertEqual(v.get("/demo/estado").status_code, 200)

    def test_los_archivos_llevan_la_version_en_su_direccion(self):
        for ruta in ("/", "/panel", f"/h/{self.a.demo['huesped']}"):
            enlaces = re.findall(r'(?:src|href)="(/static/[^"]+)"', self.a.get(ruta).text)
            self.assertGreater(len(enlaces), 3, ruta)
            for enlace in enlaces:
                self.assertRegex(enlace, r"\?v=[0-9a-f]{10}$")
                self.assertEqual(self.a.get(enlace).status_code, 200, enlace)

    def test_el_qr_abre_la_misma_demo_en_otro_movil(self):
        movil = httpx.Client(base_url=self.url)
        enlace = f"/h/{self.a.demo['huesped']}"
        self.assertEqual(movil.get(enlace).status_code, 307)
        self.assertEqual(movil.get(enlace, params={"v": self.a.demo["invitacion"]}).status_code, 200)
        self.assertEqual(movil.get(enlace + "/info").json(), {"habitacion": "204"})


class TestDemoEnNavegador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = cls.enterClassContext(ServidorDemo())
        cls.navegador = abrir_navegador(cls.enterClassContext(sync_playwright()))
        cls.addClassCleanup(cls.navegador.close)

    def abrir(self, contexto):
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda e: self.errores.append(str(e)))
        pagina.on("request", lambda r: self.peticiones.append(r.url))
        pagina.goto(self.servidor.url)
        return pagina

    def setUp(self):
        self.errores, self.peticiones = [], []

    def tearDown(self):
        self.assertEqual(self.errores, [])
        fuera = [u for u in self.peticiones if "gstatic.com/firebase" in u or "mymemory" in u or "cloudinary" in u]
        self.assertEqual(fuera, [])

    def test_recorrido_completo_y_recuperar_la_demo(self):
        contexto = self.navegador.new_context(locale="es-ES", viewport={"width": 1280, "height": 800})
        self.addCleanup(contexto.close)
        p = self.abrir(contexto)
        p.get_by_text("Ver huésped y personal a la vez").click()
        huesped, personal = p.frame_locator("#marco-huesped"), p.frame_locator("#marco-personal")

        huesped.locator("#f-nombre-onboarding").fill("Prueba")
        huesped.locator("#btn-continuar-onboarding").click()
        huesped.locator("#card-mant").click()
        huesped.get_by_role("button", name="Otro").click()
        huesped.locator("#f-desc-mant").fill("No cierra la ventana")
        huesped.locator("#btn-send-mant").click()
        expect(huesped.locator("#codigo-valor")).to_contain_text("INC-")

        # Llega al panel sin tocar nada, y la respuesta vuelve al huésped también sola
        tarjeta = personal.locator(".card", has_text="No cierra la ventana")
        expect(tarjeta).to_be_visible(timeout=5000)
        huesped.locator("#btn-nueva").click()
        huesped.locator("#link-mis-solicitudes").click()
        expect(huesped.locator(".mis-item")).to_have_count(1)
        tarjeta.get_by_role("button").click()
        personal.locator("#nota-cliente-inp").fill("Subimos ahora")
        personal.get_by_role("button", name="En curso", exact=True).click()
        personal.get_by_role("button", name="Guardar cambios").first.click()
        expect(huesped.locator(".mis-nota")).to_contain_text("Subimos ahora", timeout=8000)

        for rol, texto in (("gobernanta", "Gobernanta"), ("limpiadora", "Marta"), ("admin", "Admin")):
            p.locator("#rol").select_option(rol)
            expect(personal.locator(".topbar-meta", has_text=texto)).to_be_visible()
        personal.locator("#nav-habitaciones").click()
        personal.get_by_role("button", name="QR", exact=True).first.click()
        expect(personal.locator("#sheet-qr-body")).to_contain_text("?v=")

        # Cierra la pestaña y vuelve
        p.close()
        p = self.abrir(contexto)
        p.get_by_text("Continuar donde lo dejaste").click()
        expect(p.frame_locator("#marco-personal").locator(".card", has_text="No cierra la ventana")).to_be_visible()

        p.locator("#btn-salir").click()
        p.locator("#btn-cero").click()
        p.get_by_text("Ver huésped y personal a la vez").click()
        personal = p.frame_locator("#marco-personal")
        expect(personal.locator(".card", has_text="Gotea el grifo")).to_have_count(0)
        expect(personal.locator(".card").first).to_be_visible()
        expect(personal.locator(".card", has_text="No cierra la ventana")).to_have_count(0)

    def test_si_la_demo_ya_no_existe_lo_dice(self):
        contexto = self.navegador.new_context(locale="es-ES")
        self.addCleanup(contexto.close)
        p = self.abrir(contexto)
        p.locator('.op[data-rol="admin"]').click()
        expect(p.frame_locator("#marco-personal").locator(".card").first).to_be_visible()
        galleta = contexto.cookies()[0]
        contexto.add_cookies([{**galleta, "value": "ya-no-existe"}])
        p.frame_locator("#marco-personal").locator("#nav-usuarios").click()
        expect(p.locator("#aviso")).to_contain_text("ha caducado")

    def test_en_el_movil_se_alterna(self):
        contexto = self.navegador.new_context(locale="es-ES", viewport={"width": 375, "height": 740})
        self.addCleanup(contexto.close)
        p = self.abrir(contexto)
        p.get_by_text("Ver huésped y personal a la vez").click()
        expect(p.locator("#marco-huesped")).to_be_visible()
        expect(p.locator("#marco-personal")).to_be_hidden()
        p.locator('[data-ver="personal"]').click()
        expect(p.locator("#marco-personal")).to_be_visible()
        self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth"), 375)


if __name__ == "__main__":
    unittest.main()
