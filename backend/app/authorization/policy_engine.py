from collections.abc import Callable
from typing import Any, Literal, overload

from sqlalchemy import Select
from sqlalchemy.orm.exc import DetachedInstanceError

from app.authorization.configured_policy import denied_actions
from app.authorization.authorization_errors import AuthorizationDenied
from app.authorization.project_policies import (
    ProjectCollection,
    is_project_member,
    is_project_owner,
    member_project_ids,
)
from app.authorization.task_policies import (
    can_delete_task,
    can_update_task,
    has_required_completion_details,
)
from app.models import Project, Task, User


def is_self(user: User, resource: User) -> bool:
    return user.id == resource.id


POLICIES: dict[str, tuple[type, Callable[[User, Any], bool]]] = {
    "auth:read_self": (User, is_self),
    "auth:logout": (User, is_self),
    "project:create": (Project, is_project_owner),
    "project:view": (Project, is_project_member),
    "project:update": (Project, is_project_owner),
    "project:delete": (Project, is_project_owner),
    "project:manage_members": (Project, is_project_owner),
    "project:audit": (Project, is_project_owner),
    "task:attach": (Task, can_update_task),
    "task:create": (Project, is_project_member),
    "task:update": (Task, can_update_task),
    "task:delete": (Task, can_delete_task),
    "task:complete": (Task, has_required_completion_details),
}


@overload
def authorize(
    user: User | None, action: Literal["project:list"], resource: ProjectCollection
) -> Select[tuple[int]]: ...


@overload
def authorize(user: User | None, action: str, resource: Project | Task | User) -> bool: ...


def authorize(user: User | None, action: str, resource: object) -> bool | Select[tuple[int]]:
    """Return an allowed decision or a collection scope, or raise AuthorizationDenied.

    Check task:update against the persisted task before checking task:complete
    against the proposed state. The completion policy never grants update access.
    """
    try:
        if not isinstance(user, User) or user.id is None or not isinstance(action, str):
            raise AuthorizationDenied()

        if action in denied_actions():
            raise AuthorizationDenied()

        if action == "project:list" and isinstance(resource, ProjectCollection):
            return member_project_ids(user.id)

        entry = POLICIES.get(action) if isinstance(action, str) else None
        if entry is not None:
            resource_type, policy = entry
            if isinstance(resource, resource_type) and policy(user, resource):
                return True
    except DetachedInstanceError as exc:
        raise AuthorizationDenied() from exc
    raise AuthorizationDenied()
