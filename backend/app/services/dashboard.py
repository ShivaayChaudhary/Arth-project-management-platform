from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.authorization.policy_engine import authorize
from app.authorization.project_policies import ProjectCollection
from app.models import Activity, Project, ProjectMember, Task, TaskStatus, User
from app.schemas.dashboard import DashboardStats
from app.services.dashboard_cache import cache_client, cache_key, read_cache, store_cache


def get_stats(db: Session, user: User) -> DashboardStats:
    scope = authorize(user, "project:list", ProjectCollection())
    cache = cache_client()
    if cache is not None:
        project_ids = list(db.scalars(scope.order_by(ProjectMember.project_id)))
        key = cache_key(user.id, project_ids, db.scalar(select(func.max(Activity.id))) or 0)
        cached = read_cache(cache, key)
        if cached is not None:
            return cached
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
    stats = DashboardStats.model_validate(db.execute(statement).mappings().one())
    if cache is not None:
        store_cache(cache, key, stats)
    return stats
