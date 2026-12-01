from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.dashboard import DashboardSummary
from app.services.task_service import TaskService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """`active_projects` equals visible projects: the baseline schema has no project status."""
    return DashboardSummary(**TaskService(db).dashboard(user))
