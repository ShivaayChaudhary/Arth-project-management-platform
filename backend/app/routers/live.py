import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException

from app.core.config import get_auth_settings
from app.core.security import get_authenticated_session
from app.database.connection import get_session_factory
from app.models.extensions import Activity
from app.services.projects import read_project

router = APIRouter()


def latest_activity(project_id: int, token: str) -> int:
    with get_session_factory()() as db:
        session = get_authenticated_session(
            db, get_auth_settings(), HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
        )
        read_project(db, session.user, project_id)
        return db.scalar(select(func.max(Activity.id)).where(Activity.project_id == project_id)) or 0


@router.websocket("/api/projects/{project_id}/live")
async def live(project_id: int, socket: WebSocket) -> None:
    await socket.accept()
    try:
        token = await asyncio.wait_for(socket.receive_text(), timeout=5)
        if len(token) > 4096:
            await socket.close(code=4401)
            return
        previous = None
        while True:
            current = await run_in_threadpool(latest_activity, project_id, token)
            if current != previous:
                await socket.send_json({"version": current})
                previous = current
            try:
                await asyncio.wait_for(socket.receive_text(), timeout=2)
                await socket.close(code=1008)
                return
            except TimeoutError:
                continue
    except WebSocketDisconnect:
        return
    except (TimeoutError, HTTPException) as exc:
        code = 4401 if getattr(exc, "status_code", 401) == 401 else 4403
        await socket.close(code=code)
