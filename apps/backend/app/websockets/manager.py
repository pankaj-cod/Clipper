"""
WebSocket connection manager + event dispatcher.
"""
import json
from collections import defaultdict
from typing import Dict, Set

import structlog
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = structlog.get_logger(__name__)

websocket_router = APIRouter()


class ConnectionManager:
    """Manages active WebSocket connections per room (project_id)."""

    def __init__(self):
        # room_id → set of active WebSocket connections
        self._rooms: Dict[str, Set[WebSocket]] = defaultdict(set)

    async def connect(self, websocket: WebSocket, room_id: str) -> None:
        await websocket.accept()
        self._rooms[room_id].add(websocket)
        logger.info("ws.connect", room_id=room_id, total=len(self._rooms[room_id]))

    def disconnect(self, websocket: WebSocket, room_id: str) -> None:
        self._rooms[room_id].discard(websocket)
        if not self._rooms[room_id]:
            del self._rooms[room_id]
        logger.info("ws.disconnect", room_id=room_id)

    async def broadcast(self, room_id: str, event: dict) -> None:
        """Broadcast an event to all connections in a room."""
        dead = set()
        for ws in list(self._rooms.get(room_id, [])):
            try:
                await ws.send_text(json.dumps(event))
            except Exception:
                dead.add(ws)
        for ws in dead:
            self._rooms[room_id].discard(ws)

    async def send_personal(self, websocket: WebSocket, event: dict) -> None:
        await websocket.send_text(json.dumps(event))


manager = ConnectionManager()


# ── Event helpers ─────────────────────────────────────────────

def make_event(type: str, payload: dict) -> dict:
    """Standard event envelope."""
    return {"type": type, "payload": payload}


# ── WebSocket endpoints ───────────────────────────────────────

@websocket_router.websocket("/project/{project_id}")
async def project_ws(websocket: WebSocket, project_id: str):
    """
    Per-project WebSocket room.

    Event types emitted by server:
      - clip.upload.progress   { clip_id, progress }
      - clip.processing.done   { clip_id, metadata }
      - clip.transcription.done{ clip_id, segments }
      - timeline.updated       { version, data }
      - export.progress        { job_id, progress }
      - export.done            { job_id, output_url }
      - ai.thinking            { message }
      - ai.edit.applied        { diff }
      - error                  { message }

    Event types received from client:
      - timeline.update        { data }
      - ai.command             { instruction }
      - ping                   {}
    """
    await manager.connect(websocket, project_id)
    try:
        await manager.send_personal(
            websocket,
            make_event("connected", {"project_id": project_id}),
        )

        while True:
            raw = await websocket.receive_text()
            try:
                event = json.loads(raw)
            except json.JSONDecodeError:
                await manager.send_personal(websocket, make_event("error", {"message": "Invalid JSON"}))
                continue

            event_type = event.get("type")
            payload = event.get("payload", {})

            if event_type == "ping":
                await manager.send_personal(websocket, make_event("pong", {}))

            elif event_type == "timeline.update":
                # Broadcast to all other room members
                await manager.broadcast(
                    project_id,
                    make_event("timeline.updated", payload),
                )

            elif event_type == "ai.command":
                # Dispatch AI edit task and notify room
                from app.tasks.ai_tasks import run_ai_edit_task
                task = run_ai_edit_task.apply_async(
                    args=[project_id, payload.get("instruction"), payload.get("timeline", {})],
                    queue="ai",
                )
                await manager.send_personal(
                    websocket,
                    make_event("ai.thinking", {"task_id": task.id, "message": "Processing your instruction…"}),
                )
            else:
                await manager.send_personal(
                    websocket,
                    make_event("error", {"message": f"Unknown event type: {event_type}"}),
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket, project_id)
