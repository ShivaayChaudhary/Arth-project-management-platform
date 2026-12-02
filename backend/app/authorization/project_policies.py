from sqlalchemy import Select, select
from sqlalchemy.orm import object_session

from app.models import Project, ProjectMember, User


class ProjectCollection:
    """The project collection requires a user-specific SQL scope."""


def member_project_ids(user_id: int) -> Select[tuple[int]]:
    return select(ProjectMember.project_id).where(ProjectMember.user_id == user_id)


def is_project_member(user: User, project: Project) -> bool:
    session = object_session(project)
    if session is None or project.id is None:
        return False

    membership = member_project_ids(user.id).where(ProjectMember.project_id == project.id)
    with session.no_autoflush:
        return bool(session.scalar(select(membership.exists())))


def is_project_owner(user: User, project: Project) -> bool:
    return project.owner_id == user.id
