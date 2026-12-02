from datetime import datetime
from urllib.parse import quote

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.authorization.policy_engine import authorize
from app.core.exceptions import AppError
from app.core.responses import SuccessResponse
from app.core.security import DatabaseSession
from app.models.extensions import Activity, Attachment
from app.routers.dependencies import CurrentUser, PathId
from app.services.activity import record
from app.services.projects import read_project
from app.services.tasks import get_task, read_task

router = APIRouter(prefix="/api", tags=["activity and attachments"])
MAX_FILE_SIZE = 5 * 1024 * 1024


class ActivityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: int
    action: str
    target_id: int
    created_at: datetime


class AttachmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    size: int


def activity_for_project(db, project_id):
    entries = db.scalars(
        select(Activity).where(Activity.project_id == project_id).order_by(Activity.id.desc()).limit(50)
    )
    return SuccessResponse(data=[ActivityResponse.model_validate(entry) for entry in entries])


@router.get("/projects/{project_id}/activity")
def timeline(db: DatabaseSession, user: CurrentUser, project_id: PathId) -> SuccessResponse[list[ActivityResponse]]:
    read_project(db, user, project_id)
    return activity_for_project(db, project_id)


@router.get("/projects/{project_id}/audit")
def audit(db: DatabaseSession, user: CurrentUser, project_id: PathId) -> SuccessResponse[list[ActivityResponse]]:
    project = read_project(db, user, project_id)
    authorize(user, "project:audit", project)
    return activity_for_project(db, project_id)


@router.get("/tasks/{task_id}/attachments")
def list_attachments(db: DatabaseSession, user: CurrentUser, task_id: PathId) -> SuccessResponse[list[AttachmentResponse]]:
    read_task(db, user, task_id)
    files = db.scalars(select(Attachment).where(Attachment.task_id == task_id).order_by(Attachment.id))
    return SuccessResponse(data=[AttachmentResponse.model_validate(file) for file in files])


def save_attachment(db, user, task_id, filename, data):
    task = get_task(db, task_id, for_update=True)
    authorize(user, "project:view", task.project)
    authorize(user, "task:attach", task)
    file = Attachment(task_id=task.id, filename=filename, size=len(data), content=data)
    db.add(file)
    db.flush()
    record(db, user.id, task.project_id, "attachment.added", task.id)
    db.commit()
    return SuccessResponse(data=AttachmentResponse.model_validate(file))


@router.post("/tasks/{task_id}/attachments", status_code=201)
async def upload_attachment(
    request: Request, db: DatabaseSession, user: CurrentUser, task_id: PathId, filename: str
) -> SuccessResponse[AttachmentResponse]:
    if not filename.strip() or len(filename) > 255 or any(
        char in "/\\" or not char.isprintable() for char in filename
    ):
        raise AppError(422, "invalid_filename", "Choose a valid file name.")
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_FILE_SIZE:
            raise AppError(413, "file_too_large", "Attachments must be 5 MB or smaller.")
        data.extend(chunk)
    return await run_in_threadpool(save_attachment, db, user, task_id, filename, bytes(data))


@router.get("/tasks/{task_id}/attachments/{file_id}")
def download_attachment(db: DatabaseSession, user: CurrentUser, task_id: PathId, file_id: PathId) -> Response:
    read_task(db, user, task_id)
    file = db.scalar(select(Attachment).where(Attachment.id == file_id, Attachment.task_id == task_id))
    if file is None:
        raise AppError(404, "attachment_not_found", "Attachment not found.")
    return Response(file.content, media_type="application/octet-stream", headers={
        "Content-Disposition": f"attachment; filename*=UTF-8''{quote(file.filename, safe='')}",
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    })
