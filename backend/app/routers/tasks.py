from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.responses import DeletionResponse, ErrorResponse, SuccessResponse
from app.core.security import DatabaseSession
from app.routers.dependencies import CurrentUser, PathId
from app.schemas.tasks import TaskFilters, TaskPage, TaskPatch, TaskQuery, TaskResponse, TaskWrite
from app.services import tasks

router = APIRouter(
    prefix="/api",
    tags=["tasks"],
    responses={code: {"model": ErrorResponse} for code in (401, 403, 404, 422)},
)


@router.post("/projects/{project_id}/tasks", status_code=status.HTTP_201_CREATED)
def create_task(
    db: DatabaseSession, user: CurrentUser, project_id: PathId, payload: TaskWrite
) -> SuccessResponse[TaskResponse]:
    task = tasks.create_task(db, user, project_id, payload)
    return SuccessResponse(data=TaskResponse.model_validate(task))


@router.get("/projects/{project_id}/tasks")
def list_project_tasks(
    db: DatabaseSession, user: CurrentUser, project_id: PathId, filters: Annotated[TaskQuery, Query()]
) -> SuccessResponse[TaskPage]:
    return SuccessResponse(data=tasks.list_project_tasks(db, user, project_id, filters))


@router.get("/tasks")
def list_tasks(
    db: DatabaseSession, user: CurrentUser, filters: Annotated[TaskFilters, Query()]
) -> SuccessResponse[TaskPage]:
    return SuccessResponse(data=tasks.list_tasks(db, user, filters, filters.project_id))


@router.get("/tasks/{task_id}")
def get_task(
    db: DatabaseSession, user: CurrentUser, task_id: PathId
) -> SuccessResponse[TaskResponse]:
    task = tasks.read_task(db, user, task_id)
    return SuccessResponse(data=TaskResponse.model_validate(task))


@router.put("/tasks/{task_id}")
def replace_task(
    db: DatabaseSession, user: CurrentUser, task_id: PathId, payload: TaskWrite
) -> SuccessResponse[TaskResponse]:
    task = tasks.update_task(db, user, task_id, payload)
    return SuccessResponse(data=TaskResponse.model_validate(task))


@router.patch("/tasks/{task_id}")
def patch_task(
    db: DatabaseSession, user: CurrentUser, task_id: PathId, payload: TaskPatch
) -> SuccessResponse[TaskResponse]:
    task = tasks.update_task(db, user, task_id, payload)
    return SuccessResponse(data=TaskResponse.model_validate(task))


@router.delete("/tasks/{task_id}")
def delete_task(
    db: DatabaseSession, user: CurrentUser, task_id: PathId
) -> SuccessResponse[DeletionResponse]:
    tasks.delete_task(db, user, task_id)
    return SuccessResponse(data=DeletionResponse(id=task_id))
