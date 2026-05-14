"""WebSocket endpoint for real-time tour scan updates."""

import json
import logging
from typing import Any

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Active WebSocket connections grouped by client_id
_connections: dict[int, list[WebSocket]] = {}


async def broadcast_scan_event(client_id: int, data: dict[str, Any]) -> None:
    """Broadcast a scan event to all connected WebSocket clients for a given client_id."""
    if client_id not in _connections:
        return

    disconnected = []
    for ws in _connections[client_id]:
        try:
            await ws.send_text(json.dumps(data))
        except Exception:
            disconnected.append(ws)

    # Clean up disconnected sockets
    for ws in disconnected:
        _connections[client_id].remove(ws)


@router.websocket("/ws/live")
async def websocket_live(websocket: WebSocket, client_id: int = Query(...)):
    """WebSocket for real-time scan updates. Server sends scan events to connected clients."""
    await websocket.accept()

    if client_id not in _connections:
        _connections[client_id] = []
    _connections[client_id].append(websocket)
    logger.info(f"WebSocket connected for client_id={client_id}")

    try:
        while True:
            # Keep connection alive, listen for client messages (ping/pong)
            await websocket.receive_text()
    except WebSocketDisconnect:
        _connections[client_id].remove(websocket)
        logger.info(f"WebSocket disconnected for client_id={client_id}")
