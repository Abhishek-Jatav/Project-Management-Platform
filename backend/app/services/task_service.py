import logging
import uuid

from sqlalchemy.orm import Session

from app.core.errors import NotFound, ValidationFailure
from app.models import Project, Task, TaskStatus, User
from app.policies import Action, ProjectResource, completion_problems, require
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreate, TaskOut, TaskPage, TaskUpdate
from app.services._context import project_resource, task_resource

logger = logging.getLogger("app.tasks")


class TaskService:
    def __init__(self, db: Session):
        self.db = db
        self.projects = ProjectRepository(db)
        self.tasks = TaskRepository(db)

    # -- helpers -------------------------------------------------------
    def _project(self, project_id: uuid.UUID) -> Project:
        project = self.projects.get(project_id)
        if project is None:
            raise NotFound("Project not found.")
        return project

    def _task_and_project(self, task_id: uuid.UUID) -> tuple[Task, Project]:
        task = self.tasks.get(task_id)
        if task is None:
            raise NotFound("Task not found.")
        return task, self._project(task.project_id)

    @staticmethod
    def _check_assignee(res: ProjectResource, assignee_id: uuid.UUID | None) -> None:
        if assignee_id is not None and not res.has_access(assignee_id):
            raise ValidationFailure("Assignee must be a member of the task's project.")

    @staticmethod
    def _check_completion(title: str, assignee_id: uuid.UUID | None, res: ProjectResource) -> None:
        problems = completion_problems(title=title, assignee_id=assignee_id, project=res)
        if problems:
            raise ValidationFailure(" ".join(problems))

    # -- use cases -----------------------------------------------------
    def create(self, user: User, project_id: uuid.UUID, data: TaskCreate) -> Task:
        project = self._project(project_id)
        res = project_resource(project)
        require(user, Action.CREATE_TASK, res)
        self._check_assignee(res, data.assignee_id)
        if data.status == TaskStatus.COMPLETED:
            self._check_completion(data.title, data.assignee_id, res)
        task = Task(
            project_id=project.id,            # from the URL, validated above
            creator_id=user.id,               # from the authenticated principal
            title=data.title,
            description=data.description,
            assignee_id=data.assignee_id,
            status=data.status.value,
            priority=data.priority.value,
            due_date=data.due_date,
        )
        self.tasks.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_tasks(
        self, user: User, project_id: uuid.UUID, *, q: str | None, status: str | None,
        priority: str | None, page: int, page_size: int,
    ) -> TaskPage:
        project = self._project(project_id)
        require(user, Action.VIEW_PROJECT, project_resource(project))
        items, total = self.tasks.search(
            project.id, q=q, status=status, priority=priority, page=page, page_size=page_size
        )
        return TaskPage(
            items=[TaskOut.model_validate(t) for t in items], page=page, page_size=page_size, total=total
        )

    def get(self, user: User, task_id: uuid.UUID) -> Task:
        task, project = self._task_and_project(task_id)
        require(user, Action.VIEW_TASK, task_resource(task, project))
        return task

    def update(self, user: User, task_id: uuid.UUID, data: TaskUpdate) -> Task:
        task, project = self._task_and_project(task_id)
        res = project_resource(project)
        require(user, Action.UPDATE_TASK, task_resource(task, project))

        changes = data.model_dump(exclude_unset=True)
        for non_nullable in ("title", "priority", "status"):
            if non_nullable in changes and changes[non_nullable] is None:
                raise ValidationFailure(f"'{non_nullable}' must not be null.")

        new_assignee = changes.get("assignee_id", task.assignee_id)
        if "assignee_id" in changes and new_assignee != task.assignee_id:
            # Only a *changed* assignee must be a current member; an unchanged (possibly former-member)
            # assignment is retained as-is (rules.md 2.10) and only blocks completion.
            self._check_assignee(res, new_assignee)
        new_title = changes.get("title", task.title)
        new_status = changes.get("status", TaskStatus(task.status))
        if new_status == TaskStatus.COMPLETED:
            # Re-validated on every update of a completed task so the invariant always holds.
            self._check_completion(new_title, new_assignee, res)

        for field, value in changes.items():
            setattr(task, field, value.value if hasattr(value, "value") else value)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete(self, user: User, task_id: uuid.UUID) -> None:
        task, project = self._task_and_project(task_id)
        require(user, Action.DELETE_TASK, task_resource(task, project))
        self.tasks.delete(task)
        self.db.commit()
        logger.info("task_deleted task_id=%s by=%s", task_id, user.id)

    def dashboard(self, user: User) -> dict[str, int]:
        return self.tasks.dashboard_counts(user.id)
