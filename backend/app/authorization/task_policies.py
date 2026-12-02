from sqlalchemy import select
from sqlalchemy.orm import object_session

from app.authorization.project_policies import is_project_owner
from app.models import Task, TaskStatus, User


def can_update_task(user: User, task: Task) -> bool:
    return user.id in (task.created_by, task.assignee_id)


def can_delete_task(user: User, task: Task) -> bool:
    return (
        task.status == TaskStatus.TODO
        and task.project is not None
        and is_project_owner(user, task.project)
    )


def has_required_completion_details(user: User, task: Task) -> bool:
    if not (
        task.assignee_id is not None
        and 1 <= task.assignee_id <= 2**31 - 1
        and task.title
        and task.title.strip()
        and task.description
        and task.description.strip()
    ):
        return False

    session = object_session(task) or object_session(user)
    if session is None:
        return False
    with session.no_autoflush:
        return session.scalar(select(User.id).where(User.id == task.assignee_id)) is not None
