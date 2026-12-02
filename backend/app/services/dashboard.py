from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import ProjectCollection
from app.models import Project, Task, TaskStatus, User
from app.schemas.dashboard import DashboardStats


def get_stats(db: Session, user: User) -> DashboardStats:
    scope = authorize(user, "project:list", ProjectCollection())
    pending = Task.status != TaskStatus.COMPLETED
    statement = (
        select(
            func.count(Project.id.distinct()).label("total_projects"),
            func.count(case((pending, Project.id)).distinct()).label("active_projects"),
            func.count(Task.id).label("total_tasks"),
            func.count(case((Task.status == TaskStatus.COMPLETED, Task.id))).label("completed_tasks"),
            func.count(case((pending, Task.id))).label("pending_tasks"),
        )
        .select_from(Project)
        .outerjoin(Task, Task.project_id == Project.id)
        .where(Project.id.in_(scope))
    )
    return DashboardStats.model_validate(db.execute(statement).mappings().one())
