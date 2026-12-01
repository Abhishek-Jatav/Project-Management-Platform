import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Task
from app.repositories.project_repository import ProjectRepository


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, task_id: uuid.UUID) -> Task | None:
        return self.db.get(Task, task_id)

    def add(self, task: Task) -> Task:
        self.db.add(task)
        self.db.flush()
        return task

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.flush()

    def search(
        self,
        project_id: uuid.UUID,
        *,
        q: str | None,
        status: str | None,
        priority: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[Task], int]:
        """Filtered, paginated listing for ONE project (caller has already authorized it)."""
        conds = [Task.project_id == project_id]
        if q:
            like = f"%{_escape_like(q.strip().lower())}%"
            conds.append(
                or_(
                    func.lower(Task.title).like(like, escape="\\"),
                    func.lower(func.coalesce(Task.description, "")).like(like, escape="\\"),
                )
            )
        if status:
            conds.append(Task.status == status)
        if priority:
            conds.append(Task.priority == priority)

        total = self.db.scalar(select(func.count()).select_from(Task).where(*conds)) or 0
        stmt = (
            select(Task)
            .where(*conds)
            .order_by(Task.created_at.desc(), Task.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self.db.scalars(stmt)), total

    def dashboard_counts(self, user_id: uuid.UUID) -> dict[str, int]:
        """Counts scoped to projects the user can access (scope applied before aggregation)."""
        accessible = ProjectRepository(self.db).accessible_ids_select(user_id)
        total_projects = self.db.scalar(select(func.count()).select_from(accessible.subquery())) or 0
        total_tasks = self.db.scalar(
            select(func.count()).select_from(Task).where(Task.project_id.in_(accessible))
        ) or 0
        completed = self.db.scalar(
            select(func.count())
            .select_from(Task)
            .where(Task.project_id.in_(accessible), Task.status == "Completed")
        ) or 0
        return {
            "total_projects": total_projects,
            "active_projects": total_projects,  # no lifecycle field: visible == active
            "total_tasks": total_tasks,
            "completed_tasks": completed,
            "pending_tasks": total_tasks - completed,
        }
