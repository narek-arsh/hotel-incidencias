import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool

from app.auth import get_current_user
from app.database import SessionLocal
from app.websocket_manager import manager

router = APIRouter()
ESPERA_TOKEN_SEG = 10


def _comprobar(token: str) -> None:
    with SessionLocal() as db:
        get_current_user(token, db)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Avisos en tiempo real para el personal.

    El token llega en el primer mensaje y no en la dirección, para que no quede
    escrito en los registros del servidor.
    """
    await websocket.accept()
    try:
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
