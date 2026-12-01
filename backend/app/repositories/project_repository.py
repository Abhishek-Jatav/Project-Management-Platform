import uuid

from sqlalchemy import delete, exists, or_, select
from sqlalchemy.orm import Session

from app.models import Project, ProjectMember, Task


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, project_id: uuid.UUID) -> Project | None:
        return self.db.get(Project, project_id)

    @staticmethod
    def accessible_clause(user_id: uuid.UUID):
        """SQL predicate: user is owner OR has a membership row."""
        return or_(
            Project.owner_id == user_id,
            exists().where(ProjectMember.project_id == Project.id, ProjectMember.user_id == user_id),
        )

    def accessible_ids_select(self, user_id: uuid.UUID):
        return select(Project.id).where(self.accessible_clause(user_id))

    def list_accessible(self, user_id: uuid.UUID) -> list[Project]:
        stmt = (
            select(Project)
            .where(self.accessible_clause(user_id))
            .order_by(Project.created_at.desc(), Project.id)
        )
        return list(self.db.scalars(stmt).unique())

    def add(self, project: Project) -> Project:
        self.db.add(project)
        self.db.flush()
        return project

    def add_member(self, project_id: uuid.UUID, user_id: uuid.UUID) -> ProjectMember:
        member = ProjectMember(project_id=project_id, user_id=user_id)
        self.db.add(member)
        self.db.flush()
        return member

    def get_member(self, project_id: uuid.UUID, user_id: uuid.UUID) -> ProjectMember | None:
        return self.db.scalar(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
            )
        )

    def remove_member(self, member: ProjectMember) -> None:
        self.db.delete(member)
        self.db.flush()

    def delete_with_dependents(self, project: Project) -> None:
        """Hard delete: tasks -> memberships -> project, inside the caller's transaction."""
        self.db.execute(delete(Task).where(Task.project_id == project.id))
        self.db.execute(delete(ProjectMember).where(ProjectMember.project_id == project.id))
        self.db.expire(project)
        self.db.execute(delete(Project).where(Project.id == project.id))
        self.db.flush()
