"""La web: archivos enlazados, copia sin conexión y textos escapados."""

import re
import unittest

from tests.base import RAIZ, client

PWA = RAIZ / "pwa"
# Campos que escribe una persona (huésped o personal)
CAMPOS = "nombre|nombre_huesped|username|planta|numero|habitacion|descripcion|texto|nota_cliente|codigo"
# ${inc.nombre}, ${inc.nombre || ""}… pero no ${esc(inc.nombre)}
SIN_ESCAPAR = re.compile(r">[^<>`]*\$\{\s*\w+(\??\.\w+)*\??\.(" + CAMPOS + r")\s*(\|\|[^}]*)?\}")


class TestWeb(unittest.TestCase):
    def enlazados(self, pagina):
        html = (PWA / pagina).read_text(encoding="utf-8")
        return re.findall(r'(?:src|href)="(/static/[^"]+)"', html)

    def test_los_archivos_enlazados_existen_y_se_guardan_sin_conexion(self):
        guardados = (PWA / "sw.js").read_text(encoding="utf-8")
        todos = set()
        for pagina in ("index.html", "huesped.html"):
            rutas = self.enlazados(pagina)
            self.assertGreater(len(rutas), 5)
            for ruta in rutas:
                r = client.get(ruta)
                self.assertEqual(r.status_code, 200, ruta)
                self.assertEqual(r.headers["cache-control"], "no-cache")
                self.assertIn(f'"{ruta}"', guardados)
            todos.update(rutas)
        en_disco = {"/static/" + a.relative_to(PWA).as_posix()
                    for c in ("js", "css") for a in (PWA / c).rglob("*.*")}
        self.assertEqual(todos, en_disco)

    def test_lo_que_se_guarda_sin_conexion_existe(self):
        lista = (PWA / "sw.js").read_text(encoding="utf-8").split("];")[0]
        for ruta in re.findall(r'"(/[^"]*)"', lista):
            self.assertEqual(client.get(ruta).status_code, 200, ruta)

    def test_los_textos_de_personas_van_escapados(self):
        """Red sencilla: avisa si alguien pinta uno de esos campos sin pasar por esc()."""
        for archivo in (PWA / "js").rglob("*.js"):
            hallado = SIN_ESCAPAR.search(archivo.read_text(encoding="utf-8"))
            self.assertIsNone(hallado, f"{archivo.name}: {hallado and hallado.group(0)}")


if __name__ == "__main__":
    unittest.main()
