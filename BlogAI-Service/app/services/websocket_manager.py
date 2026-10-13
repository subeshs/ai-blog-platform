import json
import logging
from typing import List, Dict, Any
from fastapi import WebSocket

logger = logging.getLogger("blog_ai_service.websocket_manager")


class WebSocketManager:
    """
    Manages active WebSocket connections from admin client interfaces.
    Broadcasts real-time events for topic discovery runs, scheduler state changes,
    and draft notifications without requiring constant HTTP polling.
    """

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("WebSocket client connected. Active connections: %d", len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info("WebSocket client disconnected. Active connections: %d", len(self.active_connections))

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast JSON message to all connected admin clients."""
        if not self.active_connections:
            return

        payload = json.dumps(message)
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception as exc:
                logger.warning("Failed to send WebSocket message to client: %s", exc)
                dead_connections.append(connection)

        for dead in dead_connections:
            self.disconnect(dead)


websocket_manager = WebSocketManager()
