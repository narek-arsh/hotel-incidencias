"""Arranca la aplicación de verdad en un puerto libre, para probarla desde fuera."""

import socket
import threading
import time

import uvicorn

from tests.base import main


class Servidor:
    def __enter__(self):
        enchufe = socket.socket()
        enchufe.bind(("127.0.0.1", 0))
        self.url = f"http://127.0.0.1:{enchufe.getsockname()[1]}"
        self.uvicorn = uvicorn.Server(uvicorn.Config(main.app, log_level="error"))
        self.hilo = threading.Thread(target=self.uvicorn.run, kwargs={"sockets": [enchufe]}, daemon=True)
        self.hilo.start()
        limite = time.time() + 20
        while not self.uvicorn.started:
            if time.time() > limite:
                raise RuntimeError("El servidor de pruebas no arranca")
            time.sleep(0.05)
        return self

    def __exit__(self, *_):
        self.uvicorn.should_exit = True
        self.hilo.join(10)
