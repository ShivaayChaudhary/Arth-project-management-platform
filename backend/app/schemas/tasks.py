from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import TaskPriority, TaskStatus
from app.schemas.projects import EntityId, Name


class TaskWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Name
    description: str | None = None
    assignee_id: EntityId | None = None
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.TODO
    due_date: datetime | None = None


class TaskPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Name | None = None
    description: str | None = None
    assignee_id: EntityId | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    due_date: datetime | None = None

    @field_validator("title", "priority", "status")
    @classmethod
    def reject_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Field cannot be null.")
        return value


class TaskQuery(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    search: Annotated[str, Field(max_length=255)] | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    page: Annotated[int, Field(ge=1, le=2**31 - 1)] = 1
    limit: Annotated[int, Field(ge=1, le=100)] = 20


class TaskFilters(TaskQuery):
    project_id: EntityId | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: str | None
    created_by: int
    assignee_id: int | None
    priority: TaskPriority
    status: TaskStatus
    due_date: datetime | None
    created_at: datetime
    updated_at: datetime


class TaskPage(BaseModel):
    items: list[TaskResponse]
    total: int
    page: int
    limit: int
