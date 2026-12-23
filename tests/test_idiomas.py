"""Los tres idiomas: ningún texto sin traducir y el idioma del navegador."""

import json
import re
import unittest
from html.parser import HTMLParser

from tests.base import RAIZ
from tests.test_demo import ServidorDemo
from tests.test_pantallas import abrir_navegador, expect, sync_playwright

PWA = RAIZ / "pwa"
IGUALES = {"Hotel Demo", "Español", "English", "Português", "María García", "maria", "••••••"}  # no se traducen


def leer(ruta):
    return ruta.read_text(encoding="utf-8")


def textos():
    js = leer(PWA / "js" / "textos.js")
    return json.loads(js[js.index("{"):js.rindex("}") + 1])


class Textos(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.hallados, self.etiqueta = [], ""
        self.feed(html[html.index("<body"):])

    def handle_starttag(self, etiqueta, atributos):
        self.etiqueta = etiqueta
        self.hallados += [v for k, v in atributos if k in ("placeholder", "title", "aria-label")]

    def handle_data(self, texto):
        if self.etiqueta != "script":
            self.hallados.append(" ".join(texto.split()))


class TestTextos(unittest.TestCase):
    def setUp(self):
        self.textos = textos()

    def faltan(self, usados):
        return sorted({t for t in usados if re.search(r"[^\W\d_]{2}", t)} - set(self.textos) - IGUALES)

    def test_cada_texto_tiene_ingles_y_portugues_con_los_mismos_huecos(self):
        for es, traducciones in self.textos.items():
            self.assertEqual(len(traducciones), 2, es)
            for t in traducciones:
                self.assertTrue(t.strip(), es)
                self.assertEqual(sorted(re.findall(r"\{\w+\}", t)), sorted(re.findall(r"\{\w+\}", es)), es)

    def test_no_falta_ningun_texto_de_las_paginas(self):
        for pagina in ("index.html", "demo/index.html"):
            hallados = [t for t in Textos(leer(PWA / pagina)).hallados if not t.startswith("101")]
            self.assertEqual(self.faltan(hallados), [], pagina)

    def test_no_falta_ningun_texto_de_los_scripts(self):
        usados = []
        for carpeta in ("js/panel", "demo"):
            for archivo in (PWA / carpeta).glob("*.js"):
                usados += re.findall(r'\btr\("([^"]+)"', leer(archivo)) + re.findall(r'trError\([^"\n]*, "([^"]+)"', leer(archivo))
        self.assertGreater(len(usados), 100)
        self.assertEqual(self.faltan(usados), [])

    def test_no_falta_ningun_mensaje_del_servidor(self):
        usados = []
        for archivo in [RAIZ / "main.py", *(RAIZ / "app").rglob("*.py")]:
            usados += re.findall(r'"?detail"?\s*[=:]\s*"([^"]+)"', leer(archivo))
        self.assertGreater(len(usados), 25)
        self.assertEqual(self.faltan(usados), [])

    def test_la_pagina_del_huesped_tiene_los_mismos_textos_en_los_tres_idiomas(self):
        js = leer(PWA / "js" / "huesped" / "textos.js")
        partes = re.split(r"^  (?:es|en|pt): \{$", js, flags=re.M)[1:]
        claves = [re.findall(r"^\s+(\w+):", p, flags=re.M) for p in partes]
        self.assertEqual(len(claves), 3)
        self.assertEqual(claves[0], claves[1])
        self.assertEqual(claves[0], claves[2])


class TestIdiomaDelNavegador(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = cls.enterClassContext(ServidorDemo())
        cls.navegador = abrir_navegador(cls.enterClassContext(sync_playwright()))
        cls.addClassCleanup(cls.navegador.close)

    def abrir(self, idioma):
        contexto = self.navegador.new_context(locale=idioma, viewport={"width": 1280, "height": 800})
        self.addCleanup(contexto.close)
        p = contexto.new_page()
        p.on("pageerror", lambda e: self.errores.append(str(e)))
        p.goto(self.servidor.url)
        return p

    def setUp(self):
        self.errores = []
        self.addCleanup(lambda: self.assertEqual(self.errores, []))

    def test_se_abre_en_el_idioma_del_navegador(self):
        for navegador, idioma, texto in (
            ("es-MX", "es", "Elige cómo quieres entrar"), ("en-US", "en", "Choose how you want"),
            ("pt-PT", "pt", "Escolha como você"), ("de-DE", "en", "Choose how you want"),
        ):
            p = self.abrir(navegador)
            expect(p.locator(".intro")).to_contain_text(texto)
            self.assertEqual(p.evaluate("document.documentElement.lang"), idioma)

    def sin_espanol(self, marco, columna):
        """Nada de lo que se ve coincide con un texto en español que tenga otra traducción."""
        iguales = {t[columna].lower() for t in textos().values()}
        espanol = {es.lower() for es, t in textos().items()} - iguales
        visto = [t.strip().lower() for t in marco.locator("body").inner_text().splitlines()]
        self.assertGreater(len(visto), 5)
        self.assertEqual([t for t in visto if t in espanol or t.startswith(("hab.", "huésped"))], [])

    def test_todas_las_pantallas_en_ingles_y_portugues(self):
        for columna, (idioma, ambos, gestionar, ejemplo) in enumerate((
            ("en-GB", "See guest and staff", "Manage", "The lock jams"),
            ("pt-BR", "Ver hóspede e equipe", "Gerenciar", "A fechadura emperra"),
        )):
            p = self.abrir(idioma)
            self.sin_espanol(p, columna)
            p.get_by_text(ambos).click()
            huesped, personal = p.frame_locator("#marco-huesped"), p.frame_locator("#marco-personal")
            expect(huesped.locator("#h-title")).to_contain_text("204")
            self.sin_espanol(huesped, columna)
            for rol, pestanas in (
                ("mantenimiento", ["resueltas", "todas"]),
                ("gobernanta", ["nueva", "mis", "todas-gob"]),
                ("limpiadora", ["nueva", "historico", "mis"]),
                ("admin", ["usuarios", "habitaciones", "todas"]),
            ):
                p.locator("#rol").select_option(rol)
                inicial = "#screen-limpiadora.active" if rol in ("gobernanta", "limpiadora") else "#screen-mantenimiento.active"
                expect(personal.locator(inicial)).to_be_visible()
                for pestana in pestanas:
                    personal.locator(f"#nav-{pestana}").click()
                    p.wait_for_timeout(300)
                    self.sin_espanol(personal, columna)
                if rol == "limpiadora":
                    continue
                personal.get_by_role("button", name=gestionar).first.click()
                expect(personal.locator("#sheet-detalle.open")).to_be_visible()
                self.sin_espanol(personal, columna)
                if rol == "mantenimiento":
                    personal.locator(".sheet-close:visible").click()
                    personal.locator(".card", has_text="104").get_by_role("button").click()
                    expect(personal.locator("#sheet-detalle")).to_contain_text(ejemplo)

    def test_elegir_otro_idioma_se_recuerda_y_el_huesped_puede_tener_el_suyo(self):
        p = self.abrir("en-US")
        p.locator('[data-idioma-boton="pt"]').click()
        expect(p.locator(".intro")).to_contain_text("Escolha")
        p.reload()
        expect(p.locator(".intro")).to_contain_text("Escolha")

        p.locator(".op.destacada").click()
        huesped, personal = p.frame_locator("#marco-huesped"), p.frame_locator("#marco-personal")
        expect(huesped.locator("#btn-continuar-onboarding")).to_have_text("Continuar")
        huesped.locator('[data-lang="en"]').click()
        expect(huesped.locator("#btn-continuar-onboarding")).to_have_text("Continue")

        # Desde el perfil del panel cambian el panel y la barra de arriba; el huésped sigue en el suyo
        personal.locator(".topbar-action:visible").first.click()
        personal.locator('#sheet-perfil [data-idioma-boton="es"]').click()
        expect(personal.locator("#nav-resueltas")).to_contain_text("Resueltas")
        expect(p.locator("#btn-salir")).to_have_text("Salir")
        expect(huesped.locator("#btn-continuar-onboarding")).to_have_text("Continue")


if __name__ == "__main__":
    unittest.main()
