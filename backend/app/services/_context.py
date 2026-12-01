"""Helpers that turn persisted records into policy resource contexts."""
from app.models import Project, Task
from app.policies import ProjectResource, TaskResource


def project_resource(project: Project) -> ProjectResource:
    return ProjectResource(
        project_id=project.id,
        owner_id=project.owner_id,
        member_ids=frozenset(m.user_id for m in project.members),
    )


def task_resource(task: Task, project: Project) -> TaskResource:
    return TaskResource(
        project=project_resource(project),
        creator_id=task.creator_id,
        assignee_id=task.assignee_id,
        status=task.status,
    )
