import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound, ValidationFailure
from app.models import Project, User
from app.policies import Action, require
from app.repositories.project_repository import ProjectRepository
from app.repositories.user_repository import UserRepository
from app.schemas.project import MemberAdd, MemberOut, ProjectCreate, ProjectDetail, ProjectUpdate
from app.schemas.user import UserSummary
from app.services._context import project_resource

logger = logging.getLogger("app.projects")


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.projects = ProjectRepository(db)
        self.users = UserRepository(db)

    # -- helpers -------------------------------------------------------
    def _load(self, project_id: uuid.UUID) -> Project:
        project = self.projects.get(project_id)
        if project is None:
            raise NotFound("Project not found.")
        return project

    def to_detail(self, project: Project, user: User) -> ProjectDetail:
        return ProjectDetail(
            id=project.id,
            name=project.name,
            description=project.description,
            owner_id=project.owner_id,
            created_at=project.created_at,
            updated_at=project.updated_at,
            owner=UserSummary.model_validate(project.owner),
            members=[
                MemberOut(user=UserSummary.model_validate(m.user), added_at=m.created_at)
                for m in project.members
            ],
            is_owner=project.owner_id == user.id,
        )

    # -- use cases -----------------------------------------------------
    def create(self, user: User, data: ProjectCreate) -> Project:
        # owner_id always comes from the authenticated principal
        project = Project(name=data.name, description=data.description, owner_id=user.id)
        self.projects.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def list_for(self, user: User) -> list[Project]:
        return self.projects.list_accessible(user.id)

    def get(self, user: User, project_id: uuid.UUID) -> Project:
        project = self._load(project_id)
        require(user, Action.VIEW_PROJECT, project_resource(project))
        return project

    def update(self, user: User, project_id: uuid.UUID, data: ProjectUpdate) -> Project:
        project = self._load(project_id)
        require(user, Action.UPDATE_PROJECT, project_resource(project))
        changes = data.model_dump(exclude_unset=True)
        if "name" in changes and changes["name"] is None:
            raise ValidationFailure("Project name must not be null.")
        for field, value in changes.items():
            setattr(project, field, value)
        self.db.commit()
        self.db.refresh(project)
        return project

    def delete(self, user: User, project_id: uuid.UUID) -> None:
        project = self._load(project_id)
        require(user, Action.DELETE_PROJECT, project_resource(project))
        try:
            self.projects.delete_with_dependents(project)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        logger.info("project_deleted project_id=%s by=%s", project_id, user.id)

    def add_member(self, user: User, project_id: uuid.UUID, data: MemberAdd) -> Project:
        project = self._load(project_id)
        require(user, Action.MANAGE_MEMBERS, project_resource(project))
        target = self.users.get(data.user_id) if data.user_id else self.users.get_by_email(data.email or "")
        if target is None:
            raise NotFound("User not found.")
        if project_resource(project).has_access(target.id):
            raise Conflict("User is already a member of this project.")
        try:
            self.projects.add_member(project.id, target.id)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise Conflict("User is already a member of this project.")
        self.db.refresh(project)
        return project

    def remove_member(self, user: User, project_id: uuid.UUID, member_user_id: uuid.UUID) -> Project:
        project = self._load(project_id)
        require(user, Action.MANAGE_MEMBERS, project_resource(project))
        if member_user_id == project.owner_id:
            raise ValidationFailure("The project owner cannot be removed from their own project.")
        member = self.projects.get_member(project.id, member_user_id)
        if member is None:
            raise NotFound("Member not found in this project.")
        # Baseline decision (rules.md 2.10): existing task assignments are retained.
        self.projects.remove_member(member)
        self.db.commit()
        self.db.refresh(project)
        return project
