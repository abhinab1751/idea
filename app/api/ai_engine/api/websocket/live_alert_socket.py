import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import List

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        dead = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                dead.append(connection)
        for connection in dead:
            self.disconnect(connection)

    async def sendPersonal(self, websocket: WebSocket, message: dict):
        try:
            await websocket.send_text(json.dumps(message))
        except Exception:
            self.disconnect(websocket)

manager = ConnectionManager()

async def broadcast(message: dict):
    await manager.broadcast(message)

@router.websocket("/live-alerts")
async def liveAlertsSocket(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await manager.sendPersonal(websocket, {
            "type": "CONNECTION_ESTABLISHED",
            "message": "GARUDA Live Alert Stream connected.",
        })
        while True:
            data = await websocket.receive_text()
            try:
                parsed = json.loads(data)
                if parsed.get("type") == "PING":
                    await manager.sendPersonal(websocket, {"type": "PONG"})
            except Exception:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)