from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import AppError, register_exception_handlers
from app.core.logging import configure_logging, log_request
from app.core.security import DatabaseSession
from app.routers import auth, dashboard, extensions, live, projects, tasks

configure_logging()
app = FastAPI(title="ARTH Project Management Platform")
app.middleware("http")(log_request)
register_exception_handlers(app)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(extensions.router)
app.include_router(live.router)


@app.get("/healthz", include_in_schema=False)
def healthcheck(db: DatabaseSession) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise AppError(503, "database_unavailable", "Database unavailable.") from exc
    return {"status": "ok"}
