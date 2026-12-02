from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import ProjectCollection, member_project_ids
from app.core.exceptions import AppError
from app.models import ProjectMember, Task, TaskStatus, User
from app.schemas.tasks import TaskPage, TaskPatch, TaskQuery, TaskResponse, TaskWrite
from app.services.activity import notify, record
from app.services.projects import get_project


def list_tasks(
    db: Session, user: User, filters: TaskQuery, project_id: int | None = None
) -> TaskPage:
    scope = authorize(user, "project:list", ProjectCollection())
    statement = select(Task).where(Task.project_id.in_(scope))

    if project_id is not None:
        statement = statement.where(Task.project_id == project_id)
    if filters.search:
        statement = statement.where(or_(
            Task.title.icontains(filters.search, autoescape=True),
            Task.description.icontains(filters.search, autoescape=True),
        ))
    if filters.status is not None:
        statement = statement.where(Task.status == filters.status)
    if filters.priority is not None:
        statement = statement.where(Task.priority == filters.priority)

    total = db.scalar(statement.with_only_columns(func.count(Task.id), maintain_column_froms=True))
    tasks = db.scalars(
        statement.order_by(Task.id.desc())
        .offset((filters.page - 1) * filters.limit)
        .limit(filters.limit)
    )
    return TaskPage(
        items=[TaskResponse.model_validate(task) for task in tasks],
        total=total or 0,
        page=filters.page,
        limit=filters.limit,
    )


def list_project_tasks(db: Session, user: User, project_id: int, filters: TaskQuery) -> TaskPage:
    project = get_project(db, project_id)
    authorize(user, "project:view", project)
    return list_tasks(db, user, filters, project_id)


def get_task(db: Session, task_id: int, *, for_update: bool = False) -> Task:
    if for_update:
        # Project, member and task writes all take the project lock first.
        project_id = db.scalar(select(Task.project_id).where(Task.id == task_id))
        if project_id is None:
            raise AppError(404, "task_not_found", "Task not found.")
        get_project(db, project_id, for_update=True)

    task = db.get(Task, task_id)
    if task is None:
        raise AppError(404, "task_not_found", "Task not found.")
    return task


def read_task(db: Session, user: User, task_id: int) -> Task:
    task = get_task(db, task_id)
    authorize(user, "project:view", task.project)
    return task


def validate_assignee(db: Session, project_id: int, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    membership = member_project_ids(assignee_id).where(ProjectMember.project_id == project_id)
    if not db.scalar(select(membership.exists())):
        raise AppError(422, "invalid_assignee", "The assignee must be a member of the project.")


def create_task(db: Session, user: User, project_id: int, payload: TaskWrite) -> Task:
    project = get_project(db, project_id, for_update=True)
    authorize(user, "task:create", project)
    task = Task(project_id=project.id, created_by=user.id, **payload.model_dump())
    if task.status == TaskStatus.COMPLETED:
        authorize(user, "task:complete", task)
    validate_assignee(db, project.id, task.assignee_id)
    db.add(task)
    db.flush()
    record(db, user.id, project.id, "task.created", task.id)
    notify_assignee(db, task)
    db.commit()
    return task


def update_task(
    db: Session, user: User, task_id: int, payload: TaskWrite | TaskPatch
) -> Task:
    task = get_task(db, task_id, for_update=True)
    authorize(user, "project:view", task.project)
    authorize(user, "task:update", task)
    changes = payload.model_dump(exclude_unset=isinstance(payload, TaskPatch))
    proposed = Task(
        title=changes.get("title", task.title),
        description=changes.get("description", task.description),
        assignee_id=changes.get("assignee_id", task.assignee_id),
        status=changes.get("status", task.status),
    )
    if proposed.status == TaskStatus.COMPLETED:
        authorize(user, "task:complete", proposed)
    if proposed.assignee_id != task.assignee_id or (
        task.status == TaskStatus.COMPLETED and proposed.status != TaskStatus.COMPLETED
    ):
        validate_assignee(db, task.project_id, proposed.assignee_id)

    reassigned = proposed.assignee_id != task.assignee_id
    status_changed = proposed.status != task.status
    for field, value in changes.items():
        setattr(task, field, value)
    if changes:
        record(db, user.id, task.project_id, "task.status_changed" if status_changed else "task.updated", task.id)
    if reassigned:
        notify_assignee(db, task)
    db.commit()
    return task


def notify_assignee(db: Session, task: Task) -> None:
    if task.assignee_id is not None:
        assignee = db.get(User, task.assignee_id)
        notify(db, assignee.email, "You have a task assignment", f"Task #{task.id} was assigned to you.")


def delete_task(db: Session, user: User, task_id: int) -> None:
    task = get_task(db, task_id, for_update=True)
    authorize(user, "project:view", task.project)
    authorize(user, "task:delete", task)
    record(db, user.id, task.project_id, "task.deleted", task.id)
    db.delete(task)
    db.commit()
