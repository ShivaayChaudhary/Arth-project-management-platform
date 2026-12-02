from fastapi import APIRouter

from app.core.responses import ErrorResponse, SuccessResponse
from app.core.security import DatabaseSession
from app.routers.dependencies import CurrentUser
from app.schemas.dashboard import DashboardStats
from app.services.dashboard import get_stats

router = APIRouter(
    prefix="/api/dashboard",
    tags=["dashboard"],
    responses={code: {"model": ErrorResponse} for code in (401, 403)},
)


@router.get("/stats")
def dashboard_stats(db: DatabaseSession, user: CurrentUser) -> SuccessResponse[DashboardStats]:
    return SuccessResponse(data=get_stats(db, user))
