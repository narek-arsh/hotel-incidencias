import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

from tests import base  # noqa: F401  (prepara el entorno antes de importar la app)
from app import latido


class Latido(unittest.TestCase):
    def setUp(self):
        self.recibidos = recibidos = []

        class Receptor(BaseHTTPRequestHandler):
            def do_GET(self):
                recibidos.append(self.path)
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args):
                pass

        self.servidor = HTTPServer(("127.0.0.1", 0), Receptor)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.addCleanup(self.servidor.server_close)
        self.addCleanup(self.servidor.shutdown)
        self.url = f"http://127.0.0.1:{self.servidor.server_port}/aviso"

    def test_avisa_si_todo_responde(self):
        self.assertTrue(latido.enviar_latido(self.url))
        self.assertEqual(self.recibidos, ["/aviso"])

    def test_no_avisa_si_falla_la_base_de_datos(self):
        with patch.object(latido, "engine") as roto:
            roto.connect.side_effect = RuntimeError
            self.assertFalse(latido.enviar_latido(self.url))
        self.assertEqual(self.recibidos, [])

    def test_si_el_servicio_no_responde_la_app_sigue(self):
        self.assertFalse(latido.enviar_latido("http://127.0.0.1:1/aviso"))


if __name__ == "__main__":
    unittest.main()
