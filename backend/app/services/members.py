from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.authorization.policy_engine import authorize
from app.core.exceptions import AppError
from app.models import ProjectMember, Task, TaskStatus, User
from app.services.activity import notify, record
from app.services.projects import get_project, read_project


def list_members(db: Session, user: User, project_id: int) -> list[ProjectMember]:
    project = read_project(db, user, project_id)
    statement = (
        select(ProjectMember)
        .where(ProjectMember.project_id == project.id)
        .options(joinedload(ProjectMember.user))
        .order_by(ProjectMember.user_id)
    )
    return list(db.scalars(statement))


def get_membership(db: Session, project_id: int, user_id: int) -> ProjectMember | None:
    return db.scalar(select(ProjectMember).filter_by(project_id=project_id, user_id=user_id))


def add_member(db: Session, user: User, project_id: int, member_id: int) -> ProjectMember:
    project = get_project(db, project_id, for_update=True)
    authorize(user, "project:manage_members", project)
    member_user = db.get(User, member_id)
    if member_user is None:
        raise AppError(404, "user_not_found", "User not found.")
    if get_membership(db, project.id, member_id) is not None:
        raise AppError(409, "member_exists", "User already belongs to the project.")

    member = ProjectMember(project_id=project.id, user=member_user)
    db.add(member)
    record(db, user.id, project.id, "member.added", member_id)
    notify(db, member_user.email, "You joined a project", f"You were added to project #{project.id}.")
    db.commit()
    return member


def remove_member(db: Session, user: User, project_id: int, member_id: int) -> None:
    project = get_project(db, project_id, for_update=True)
    authorize(user, "project:manage_members", project)
    if member_id == project.owner_id:
        raise AppError(409, "cannot_remove_owner", "The project owner must remain a member.")
    membership = get_membership(db, project.id, member_id)
    if membership is None:
        raise AppError(404, "member_not_found", "Project member not found.")

    # Preserve historical assignees on completed tasks and reassign open work as needed.
    db.execute(
        update(Task)
        .where(
            Task.project_id == project.id,
            Task.assignee_id == member_id,
            Task.status != TaskStatus.COMPLETED,
        )
        .values(assignee_id=None)
    )
    record(db, user.id, project.id, "member.removed", member_id)
    db.delete(membership)
    db.commit()
