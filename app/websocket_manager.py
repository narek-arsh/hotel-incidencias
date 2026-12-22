from fastapi import WebSocket


class ConnectionManager:
    """Avisa a las pantallas del personal abiertas de que algo ha cambiado.

    Solo se manda qué ha pasado y el id. Cada pantalla vuelve a pedir su lista a
    la API, que es la que decide qué puede ver cada perfil.

    Las conexiones viven en la memoria de esta instancia. Si hay varias, las
    pantallas conectadas a otra se enteran con su refresco de cada 30 segundos.
    """

    def __init__(self):
        self.conexiones: set[WebSocket] = set()

    def conectar(self, websocket: WebSocket):
        self.conexiones.add(websocket)

    def desconectar(self, websocket: WebSocket):
        self.conexiones.discard(websocket)

    async def avisar(self, evento: str, incidencia_id: int):
        for conexion in list(self.conexiones):
            try:
                await conexion.send_json({"evento": evento, "incidencia_id": incidencia_id})
            except Exception:
                self.desconectar(conexion)


manager = ConnectionManager()
