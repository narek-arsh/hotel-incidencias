"""La web en un navegador real, usada como lo haría una persona.

Necesita Playwright (requirements-dev.txt). Usa su Chromium o, si no está
descargado, el Chrome o Edge del equipo. Sin navegador se salta, salvo en GitHub.
"""

import io
import os
import unittest
from unittest import mock

import httpx
from PIL import Image

from tests.base import CLAVE, Base, client, crear_usuario
from tests.servidor import Servidor

from app.models.models import RolEnum

try:
    from playwright.sync_api import Error, expect, sync_playwright
except ImportError:
    if os.environ.get("CI"):
        raise
    raise unittest.SkipTest("Playwright no está instalado")

ATAQUE = "<img src=x onerror=\"window.HACK=1\"> ');window.HACK=1;//"


def abrir_navegador(playwright):
    for canal in (None, "chrome", "msedge"):
        try:
            return playwright.chromium.launch(channel=canal)
        except Error:
            continue
    if os.environ.get("CI"):
        raise RuntimeError("No hay navegador para las pruebas")
    raise unittest.SkipTest("No hay ningún navegador")


def foto():
    salida = io.BytesIO()
    Image.new("RGB", (60, 40), "red").save(salida, "JPEG")
    return {"name": "grifo.jpg", "mimeType": "image/jpeg", "buffer": salida.getvalue()}


class TestPantallas(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.servidor = cls.enterClassContext(Servidor())
        cls.navegador = abrir_navegador(cls.enterClassContext(sync_playwright()))
        cls.addClassCleanup(cls.navegador.close)

    def setUp(self):
        super().setUp()
        self.errores = []
        self.subida = mock.patch("cloudinary.uploader.upload").start()
        self.subida.return_value = {"secure_url": self.servidor.url + "/icon-192.png"}
        mock.patch("cloudinary.api.usage", return_value={}).start()
        self.addCleanup(mock.patch.stopall)

    def pagina(self, ruta="/"):
        """Una pestaña con su propia sesión y sin salir a internet."""
        contexto = self.navegador.new_context(locale="es-ES", service_workers="block")
        self.addCleanup(contexto.close)
        contexto.route(lambda url: not url.startswith((self.servidor.url, "blob:", "data:")),
                       lambda peticion: peticion.abort())
        p = contexto.new_page()
        p.set_default_timeout(8000)
        p.on("pageerror", lambda e: self.errores.append(str(e)))
        p.on("console", lambda m: "Content Security Policy" in m.text and "://fonts." not in m.text
             and self.errores.append(m.text))
        p.goto(self.servidor.url + ruta)
        return p

    def personal(self, usuario):
        p = self.pagina()
        p.fill("#login-user", usuario)
        p.fill("#login-pass", CLAVE)
        p.click("#login-btn")
        expect(p.locator("#screen-login")).to_be_hidden()
        return p

    def huesped(self, numero, nombre="Ana"):
        hab = self.crear_habitacion(numero)
        p = self.pagina(f"/h/{hab['token']}")
        p.fill("#f-nombre-onboarding", nombre)
        p.click("#btn-continuar-onboarding")
        return p

    def pedir_toallas(self, p, fotos=()):
        p.click("#card-limp")
        p.click("#tipo-grid-limp >> text=Toallas")
        if fotos:
            p.set_input_files("#f-fotos-limp", list(fotos))
        p.click("#btn-send-limp")
        expect(p.locator("#codigo-valor")).to_contain_text("INC-")

    def sin_errores(self, *paginas):
        self.assertEqual(self.errores, [])
        for p in paginas:
            self.assertIsNone(p.evaluate("window.HACK || null"), "se ha ejecutado código de un usuario")

    # ── Acceso ──
    def test_acceso_y_bloqueo_al_quinto_fallo(self):
        crear_usuario("torpe", RolEnum.mantenimiento)
        p = self.pagina()
        p.fill("#login-user", "torpe")
        for _ in range(5):
            p.fill("#login-pass", "mala")
            p.click("#login-btn")
            expect(p.locator("#login-err")).to_have_text("Usuario o contraseña incorrectos")
            expect(p.locator("#login-btn")).to_be_enabled()
        p.fill("#login-pass", CLAVE)
        p.click("#login-btn")
        expect(p.locator("#login-err")).to_contain_text("Demasiados intentos")
        expect(p.locator("#screen-login")).to_be_visible()

    # ── Huésped ──
    def test_foto_que_falla_se_avisa_y_se_reintenta(self):
        p = self.huesped("W-101")
        self.subida.side_effect = RuntimeError("Cloudinary caído")
        self.pedir_toallas(p, [foto()])
        aviso = p.locator("#aviso-fotos-texto")
        expect(aviso).to_contain_text("1 foto(s) no se han podido subir")
        if os.environ.get("CAPTURA"):
            p.screenshot(path=os.environ["CAPTURA"])
        p.click("text=English")
        expect(aviso).to_contain_text("could not be uploaded")

        self.subida.side_effect = None
        p.click("#btn-reintentar-fotos")
        expect(aviso).to_contain_text("Photos sent")
        expect(p.locator("#btn-reintentar-fotos")).to_be_hidden()
        p.click("#btn-nueva")
        self.pedir_toallas_en_ingles_sin_fotos(p)
        expect(p.locator("#aviso-fotos")).to_be_hidden()  # el aviso anterior no se arrastra

    def pedir_toallas_en_ingles_sin_fotos(self, p):
        p.click("#card-limp")
        p.click("#tipo-grid-limp >> text=Towels")
        p.click("#btn-send-limp")
        expect(p.locator("#step3")).to_be_visible()

    def test_archivo_que_no_es_foto(self):
        p = self.huesped("W-102")
        falsa = {"name": "foto.jpg", "mimeType": "image/jpeg", "buffer": b"<script>alert(1)</script>"}
        self.pedir_toallas(p, [falsa, foto()])
        expect(p.locator("#aviso-fotos-texto")).to_contain_text("1 archivo(s) no se han aceptado")
        expect(p.locator("#btn-reintentar-fotos")).to_be_hidden()
        self.assertEqual(self.subida.call_count, 1)

    # ── Tiempo real y perfiles ──
    def test_la_solicitud_aparece_sola_y_la_tarea_llega_a_la_limpiadora(self):
        gober, mante, limpia = (self.personal(u) for u in ("gober", "mante", "limpia"))
        expect(limpia.locator("#mis-lista")).not_to_contain_text("W-103")
        huesped = self.huesped("W-103", nombre=ATAQUE[:100])
        self.pedir_toallas(huesped)

        # Mucho antes de los 30 s del refresco: solo puede venir del aviso en tiempo real
        tarjeta = gober.locator("#todas-gob-lista .card", has_text="W-103")
        expect(tarjeta).to_be_visible(timeout=5000)
        expect(mante.locator("#todas-lista")).not_to_contain_text("W-103")

        tarjeta.locator("button").click()
        gober.locator("[id^=sel-limpiadora-]").select_option(label="Limpia")
        gober.locator("#sheet-detalle-body").get_by_role("button", name="Asignar", exact=True).click()
        tarea = limpia.locator("#mis-lista .card", has_text="W-103")
        expect(tarea).to_be_visible(timeout=5000)

        tarea.locator("button").click()
        limpia.click("#estado-grid-gob [data-estado=resuelto]")
        limpia.locator("#sheet-detalle-body").get_by_role("button", name="Guardar cambios").click()
        expect(limpia.locator("#mis-lista")).not_to_contain_text("W-103", timeout=5000)
        expect(gober.locator("#todas-gob-lista")).not_to_contain_text("W-103", timeout=5000)
        huesped.click("#btn-nueva")
        huesped.click("#link-mis-solicitudes")
        expect(huesped.locator("#mis-solicitudes-lista")).to_contain_text("Resuelta")
        self.sin_errores(gober, mante, limpia, huesped)

    def test_un_refresco_no_borra_lo_que_se_esta_escribiendo(self):
        hab = self.crear_habitacion("W-104")
        self.solicitud_huesped(hab["token"], tipo_solicitud="mantenimiento", tipo="puerta")
        mante = self.personal("mante")
        mante.locator("#todas-lista .card", has_text="W-104").locator("button").click()
        mante.fill("#nuevo-comentario", "Estoy escribiendo")
        self.pedir_averia_desde_fuera("W-105")
        expect(mante.locator("#todas-lista")).to_contain_text("W-105", timeout=5000)
        expect(mante.locator("#nuevo-comentario")).to_have_value("Estoy escribiendo")
        self.sin_errores(mante)

    def pedir_averia_desde_fuera(self, numero):
        hab = self.crear_habitacion(numero)
        r = httpx.post(f"{self.servidor.url}/h/{hab['token']}", json={"tipo_solicitud": "mantenimiento", "tipo": "puerta"})
        self.assertEqual(r.status_code, 200)

    def test_nota_para_el_cliente_y_textos_con_codigo(self):
        huesped = self.huesped("W-106", nombre=ATAQUE[:100])
        huesped.click("#card-mant")
        huesped.click("#tipo-grid >> text=Otro")
        huesped.fill("#f-desc-mant", ATAQUE)
        huesped.click("#btn-send-mant")
        expect(huesped.locator("#codigo-valor")).to_contain_text("INC-")

        jefa = self.personal("jefa")
        jefa.on("dialog", lambda d: d.accept())
        jefa.locator("#todas-lista .card", has_text="W-106").locator("button").click()
        expect(jefa.locator("#sheet-detalle-body")).to_contain_text(ATAQUE)
        jefa.fill("#nota-cliente-inp", "Subimos ahora <b>mismo</b>")
        with jefa.expect_response("**/estado"):
            jefa.click("text=Enviar nota al cliente")

        huesped.click("#btn-nueva")
        huesped.click("#link-mis-solicitudes")
        expect(huesped.locator("#mis-solicitudes-lista")).to_contain_text("Subimos ahora <b>mismo</b>")
        self.sin_errores(huesped, jefa)

    # ── Administración ──
    def test_el_admin_crea_habitaciones_y_usuarios(self):
        jefa = self.personal("jefa")
        jefa.click("#nav-habitaciones")
        jefa.evaluate("openSheet('sheet-nueva-habitacion')")
        jefa.fill("#nh-numeros", "W-201\nW-202")
        jefa.click("#sheet-nueva-habitacion .btn-primary")
        expect(jefa.locator("#habitaciones-lista")).to_contain_text("W-202")

        jefa.click("#nav-usuarios")
        jefa.evaluate("openSheet('sheet-nuevo-usuario')")
        jefa.fill("#nu-nombre", "Núria O'Neil")
        jefa.fill("#nu-username", "nuria")
        jefa.fill("#nu-password", CLAVE)
        jefa.select_option("#nu-rol", "limpiadora")
        jefa.click("#sheet-nuevo-usuario .btn-primary")
        expect(jefa.locator("#usuarios-lista")).to_contain_text("Núria O'Neil")
        self.sin_errores(jefa, self.personal("nuria"))

    def test_el_personal_abre_un_aviso_y_se_le_dice_si_falla_la_foto(self):
        self.crear_habitacion("W-301")
        self.subida.side_effect = RuntimeError("Cloudinary caído")
        limpia = self.personal("limpia")
        avisos = []
        limpia.on("dialog", lambda d: (avisos.append(d.message), d.accept()))
        limpia.click("#nav-nueva")
        limpia.select_option("#f-hab", "W-301")
        limpia.click("#tab-nueva >> text=Cambio de bombilla")
        limpia.set_input_files("#foto-input", [foto()])
        limpia.click("#send-btn")
        expect(limpia.locator("#form-ok")).to_be_visible()
        self.assertEqual(len(avisos), 1)
        self.assertIn("grifo.jpg", avisos[0])
        self.assertTrue([i for i in client.get("/api/incidencias/", headers=self.admin).json()
                         if i["habitacion"] == "W-301"])
        self.sin_errores(limpia)


if __name__ == "__main__":
    unittest.main()
