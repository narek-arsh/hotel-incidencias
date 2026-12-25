import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool

from app.auth import COOKIE_SESION, mismo_origen, usuario_de_token
from app.database import nueva_sesion
from app.websocket_manager import manager

router = APIRouter()
ESPERA_TOKEN_SEG = 10


def _comprobar(token: str) -> None:
    with nueva_sesion() as db:
        usuario_de_token(token, db)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Avisos en tiempo real para el personal.

    La web se identifica con su cookie de sesión. Otros clientes mandan el token en el
    primer mensaje y no en la dirección, para que no quede en los registros del servidor.
    """
    await websocket.accept()
    try:
        token = websocket.cookies.get(COOKIE_SESION) if mismo_origen(websocket) else None
        if not token:
            token = await asyncio.wait_for(websocket.receive_text(), ESPERA_TOKEN_SEG)
        await run_in_threadpool(_comprobar, token)
    except WebSocketDisconnect:
        return
    except (HTTPException, asyncio.TimeoutError):
        await websocket.close(code=4001)
        return

    manager.conectar(websocket)
    try:
        await websocket.send_json({"evento": "conectado"})
        while True:
            await websocket.receive_text()  # solo para enterarse de que se cierra
    except WebSocketDisconnect:
        pass
    finally:
        manager.desconectar(websocket)
