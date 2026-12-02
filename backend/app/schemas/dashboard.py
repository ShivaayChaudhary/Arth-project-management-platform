from pydantic import BaseModel, Field


class DashboardStats(BaseModel):
    total_projects: int
    active_projects: int = Field(description="Projects with at least one pending task.")
    total_tasks: int
    completed_tasks: int
    pending_tasks: int = Field(description="Tasks with status Todo or In Progress.")
