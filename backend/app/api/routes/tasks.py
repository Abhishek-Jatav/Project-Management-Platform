import uuid

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import TaskPriority, TaskStatus, User
from app.schemas.task import TaskCreate, TaskOut, TaskPage, TaskUpdate
from app.services.task_service import TaskService

router = APIRouter(tags=["tasks"])


@router.post("/projects/{project_id}/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    project_id: uuid.UUID, data: TaskCreate,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return TaskService(db).create(user, project_id, data)


@router.get("/projects/{project_id}/tasks", response_model=TaskPage)
def list_tasks(
    project_id: uuid.UUID,
    q: str | None = Query(default=None, max_length=200),
    status_: TaskStatus | None = Query(default=None, alias="status"),
    priority: TaskPriority | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return TaskService(db).list_tasks(
        user, project_id, q=q,
        status=status_.value if status_ else None,
        priority=priority.value if priority else None,
        page=page, page_size=page_size,
    )


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(task_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return TaskService(db).get(user, task_id)


@router.put("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: uuid.UUID, data: TaskUpdate,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    return TaskService(db).update(user, task_id, data)


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    TaskService(db).delete(user, task_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
