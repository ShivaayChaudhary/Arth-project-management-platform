import asyncio
import json

import pytest
from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.authorization.authorization_errors import AuthorizationDenied
from app.authorization.policy_engine import authorize
from app.core.exceptions import handle_http_error
from app.database.base import Base
from app.models import Project, ProjectMember, Task, TaskStatus, User


@pytest.fixture
def resources():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            users = {
                name: User(name=name, email=f"{name}@example.com", password_hash="unused")
                for name in ("owner", "creator", "assignee", "outsider")
            }
            project = Project(name="Project", owner=users["owner"])
            other_project = Project(name="Other", owner=users["outsider"])
            task = Task(
                title="Example",
                description="Required details",
                project=project,
                creator=users["creator"],
                assignee=users["assignee"],
            )
            session.add_all([
                task,
                ProjectMember(project=project, user=users["creator"]),
                ProjectMember(project=other_project, user=users["outsider"]),
            ])
            session.commit()
            yield {**users, "project": project, "task": task}
    finally:
        engine.dispose()


@pytest.mark.parametrize(("action", "resource", "actor", "allowed"), [
    ("project:view", "project", "creator", True),
    ("project:view", "project", "owner", False),
    ("project:view", "project", "outsider", False),
    ("project:update", "project", "owner", True),
    ("project:update", "project", "creator", False),
    ("project:delete", "project", "owner", True),
    ("project:delete", "project", "creator", False),
    ("task:create", "project", "creator", True),
    ("task:create", "project", "outsider", False),
    ("task:create", "project", "owner", False),
    ("task:update", "task", "creator", True),
    ("task:update", "task", "assignee", True),
    ("task:update", "task", "owner", False),
    ("task:update", "task", "outsider", False),
    ("task:delete", "task", "owner", True),
    ("task:delete", "task", "creator", False),
    ("task:delete", "task", "assignee", False),
    ("task:complete", "task", "creator", True),
    ("auth:read_self", "creator", "creator", True),
    ("auth:read_self", "creator", "outsider", False),
    ("auth:logout", "creator", "creator", True),
    ("task:delete", "project", "owner", False),
    ("unknown", "project", "owner", False),
])
def test_authorization(resources, action, resource, actor, allowed):
    if allowed:
        assert authorize(resources[actor], action, resources[resource]) is True
    else:
        with pytest.raises(AuthorizationDenied) as denied:
            authorize(resources[actor], action, resources[resource])
        assert denied.value.status_code == 403


@pytest.mark.parametrize("status", [TaskStatus.IN_PROGRESS, TaskStatus.COMPLETED])
def test_only_todo_tasks_can_be_deleted(resources, status):
    resources["task"].status = status
    with pytest.raises(AuthorizationDenied):
        authorize(resources["owner"], "task:delete", resources["task"])


@pytest.mark.parametrize("changes", [
    {"assignee_id": None},
    {"assignee_id": 1000},
    {"title": ""},
    {"description": ""},
    {"title": " \t"},
    {"description": None},
    {"description": " \t"},
])
def test_task_completion_requires_valid_proposed_state(resources, changes):
    task = resources["task"]
    proposed = Task(**{
        "title": task.title,
        "description": task.description,
        "assignee_id": task.assignee_id,
        **changes,
    })
    with pytest.raises(AuthorizationDenied):
        authorize(resources["creator"], "task:complete", proposed)


def test_denial_uses_standard_http_response():
    with pytest.raises(AuthorizationDenied) as denied:
        authorize(None, "project:view", Project())

    response = asyncio.run(handle_http_error(Request({"type": "http"}), denied.value))
    assert response.status_code == 403
    assert json.loads(response.body) == {
        "success": False,
        "error": {"code": "forbidden", "message": "Access denied."},
    }
