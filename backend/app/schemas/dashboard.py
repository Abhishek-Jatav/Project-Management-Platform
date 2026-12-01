from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_projects: int
    active_projects: int
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
