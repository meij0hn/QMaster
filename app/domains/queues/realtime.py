from typing import Any

from fastapi import WebSocket


class DisplayConnectionManager:
    """Registry koneksi WebSocket layar display, dikelompokkan per branch_code."""

    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = {}

    async def connect(self, branch_code: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.setdefault(branch_code, set()).add(websocket)

    def disconnect(self, branch_code: str, websocket: WebSocket) -> None:
        self._connections.get(branch_code, set()).discard(websocket)

    async def broadcast(self, branch_code: str, payload: dict[str, Any]) -> None:
        for websocket in list(self._connections.get(branch_code, set())):
            try:
                await websocket.send_json(payload)
            except Exception:
                self.disconnect(branch_code, websocket)


display_manager = DisplayConnectionManager()
