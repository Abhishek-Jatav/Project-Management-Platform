import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas.project import MemberAdd, ProjectCreate, ProjectDetail, ProjectOut, ProjectUpdate
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    svc = ProjectService(db)
    return svc.to_detail(svc.create(user, data), user)


@router.get("", response_model=list[ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ProjectService(db).list_for(user)


@router.get("/{project_id}", response_model=ProjectDetail)
def get_project(project_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    svc = ProjectService(db)
    return svc.to_detail(svc.get(user, project_id), user)


@router.put("/{project_id}", response_model=ProjectDetail)
def update_project(
    project_id: uuid.UUID, data: ProjectUpdate,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    svc = ProjectService(db)
    return svc.to_detail(svc.update(user, project_id, data), user)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ProjectService(db).delete(user, project_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/members", response_model=ProjectDetail, status_code=status.HTTP_201_CREATED)
def add_member(
    project_id: uuid.UUID, data: MemberAdd,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    svc = ProjectService(db)
    return svc.to_detail(svc.add_member(user, project_id, data), user)


@router.delete("/{project_id}/members/{user_id}", response_model=ProjectDetail)
def remove_member(
    project_id: uuid.UUID, user_id: uuid.UUID,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    svc = ProjectService(db)
    return svc.to_detail(svc.remove_member(user, project_id, user_id), user)
