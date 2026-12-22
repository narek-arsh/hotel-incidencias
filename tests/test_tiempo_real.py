"""Avisos en tiempo real, contra un servidor en marcha."""

import json
import unittest

import httpx
from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

from tests.base import Base, entrar
from tests.servidor import Servidor


class TestTiempoReal(Base):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.servidor = cls.enterClassContext(Servidor())
        cls.ws_url = cls.servidor.url.replace("http", "ws") + "/ws"

    def conectar(self, usuario):
        ws = connect(self.ws_url)
        self.addCleanup(ws.close)
        ws.send(entrar(usuario).json()["access_token"])
        self.assertEqual(json.loads(ws.recv(5)), {"evento": "conectado"})
        return ws

    def test_avisa_a_todos_los_perfiles_sin_contar_nada_de_la_solicitud(self):
        hab = self.crear_habitacion("T-101")
        conexiones = [self.conectar(u) for u in ("jefa", "mante", "gober", "limpia")]
        r = httpx.post(f"{self.servidor.url}/h/{hab['token']}",
                       json={"tipo_solicitud": "limpieza", "nombre_huesped": "Ana"})
        for ws in conexiones:
            self.assertEqual(json.loads(ws.recv(5)),
                             {"evento": "nueva_incidencia", "incidencia_id": r.json()["id"]})

    def test_sin_sesion_valida_se_cierra(self):
        with connect(self.ws_url) as ws:
            ws.send("token-falso")
            with self.assertRaises(ConnectionClosed) as error:
                ws.recv(5)
            self.assertEqual(error.exception.rcvd.code, 4001)


if __name__ == "__main__":
    unittest.main()
