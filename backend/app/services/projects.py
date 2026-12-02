from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import ProjectCollection
from app.core.exceptions import AppError
from app.models import Project, ProjectMember, User
from app.schemas.projects import ProjectWrite
from app.services.activity import record


def get_project(db: Session, project_id: int, *, for_update: bool = False) -> Project:
    statement = select(Project).where(Project.id == project_id)
    if for_update:
        statement = statement.with_for_update()
    project = db.scalar(statement)
    if project is None:
        raise AppError(404, "project_not_found", "Project not found.")
    return project


def read_project(db: Session, user: User, project_id: int) -> Project:
    project = get_project(db, project_id)
    authorize(user, "project:view", project)
    return project


def list_projects(db: Session, user: User) -> list[Project]:
    scope = authorize(user, "project:list", ProjectCollection())
    return list(db.scalars(select(Project).where(Project.id.in_(scope)).order_by(Project.id)))


def create_project(db: Session, user: User, payload: ProjectWrite) -> Project:
    project = Project(owner_id=user.id, **payload.model_dump())
    authorize(user, "project:create", project)
    db.add(ProjectMember(project=project, user_id=user.id))
    db.flush()
    record(db, user.id, project.id, "project.created", project.id)
    db.commit()
    return project


def update_project(db: Session, user: User, project_id: int, payload: ProjectWrite) -> Project:
    project = get_project(db, project_id, for_update=True)
    authorize(user, "project:update", project)
    project.name = payload.name
    project.description = payload.description
    record(db, user.id, project.id, "project.updated", project.id)
    db.commit()
    return project


def delete_project(db: Session, user: User, project_id: int) -> None:
    project = get_project(db, project_id, for_update=True)
    authorize(user, "project:delete", project)
    record(db, user.id, project.id, "project.deleted", project.id)
    db.delete(project)
    db.commit()
