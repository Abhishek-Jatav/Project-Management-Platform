"""Centralized PBAC.

Single conceptual entry point: ``authorize(user, action, resource)``.
The policy is pure (no DB, no HTTP). Services load the resource context from
persisted records and translate a denied decision into HTTP 403 via ``require``.

Rules implemented here mirror ``docs/rules.md`` section 4.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

from app.core.errors import Forbidden
from app.models.enums import TaskStatus


class Action(str, Enum):
    VIEW_PROJECT = "project:view"
    UPDATE_PROJECT = "project:update"
    DELETE_PROJECT = "project:delete"
    MANAGE_MEMBERS = "project:manage_members"
    CREATE_TASK = "task:create"
    VIEW_TASK = "task:view"
    UPDATE_TASK = "task:update"
    DELETE_TASK = "task:delete"


class Principal(Protocol):
    id: uuid.UUID


@dataclass(frozen=True)
class ProjectResource:
    """Authorization context of a project: owner plus explicit member ids."""
    project_id: uuid.UUID
    owner_id: uuid.UUID
    member_ids: frozenset[uuid.UUID]

    def is_owner(self, user_id: uuid.UUID) -> bool:
        return self.owner_id == user_id

    def has_access(self, user_id: uuid.UUID) -> bool:
        """The owner counts as a member even without an explicit membership row."""
        return user_id == self.owner_id or user_id in self.member_ids


@dataclass(frozen=True)
class TaskResource:
    """Authorization context of a task. Always carries its parent project."""
    project: ProjectResource
    creator_id: uuid.UUID
    assignee_id: uuid.UUID | None
    status: str


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""


ALLOW = Decision(True)


def _deny(reason: str) -> Decision:
    return Decision(False, reason)


def authorize(user: Principal, action: Action, resource: ProjectResource | TaskResource) -> Decision:
    uid = user.id

    if isinstance(resource, ProjectResource):
        project = resource
        if action in (Action.VIEW_PROJECT, Action.CREATE_TASK):
            return ALLOW if project.has_access(uid) else _deny("You do not have access to this project.")
        if action in (Action.UPDATE_PROJECT, Action.DELETE_PROJECT, Action.MANAGE_MEMBERS):
            return ALLOW if project.is_owner(uid) else _deny("Only the project owner can perform this action.")
        return _deny("Unsupported action for a project.")

    if isinstance(resource, TaskResource):
        task, project = resource, resource.project
        if action == Action.VIEW_TASK:
            return ALLOW if project.has_access(uid) else _deny("You do not have access to this project.")
        if action == Action.UPDATE_TASK:
            # Creator/assignee relationship does not override the need for project access.
            if not project.has_access(uid):
                return _deny("You do not have access to this project.")
            if uid == task.creator_id or (task.assignee_id is not None and uid == task.assignee_id):
                return ALLOW
            return _deny("Only the task creator or assignee can update this task.")
        if action == Action.DELETE_TASK:
            if not project.is_owner(uid):
                return _deny("Only the project owner can delete tasks.")
            if task.status != TaskStatus.TODO.value:
                return _deny("Only tasks in 'Todo' status can be deleted.")
            return ALLOW
        return _deny("Unsupported action for a task.")

    return _deny("Unknown resource.")


def require(user: Principal, action: Action, resource: ProjectResource | TaskResource) -> None:
    """Raise Forbidden (HTTP 403) if the action is not allowed."""
    decision = authorize(user, action, resource)
    if not decision.allowed:
        raise Forbidden(decision.reason or "You do not have permission to perform this action.")


def completion_problems(
    *, title: str | None, assignee_id: uuid.UUID | None, project: ProjectResource | None
) -> list[str]:
    """Return why a task cannot be 'Completed' (empty list = it can). See rules.md section 5.

    Required: non-empty title, valid assignee (a current member/owner of the project),
    valid parent project. Description and due date stay optional.
    """
    problems: list[str] = []
    if not title or not title.strip():
        problems.append("A completed task must have a non-empty title.")
    if project is None:
        problems.append("A completed task must belong to a valid project.")
    if assignee_id is None:
        problems.append("A task without an assignee cannot be completed.")
    elif project is not None and not project.has_access(assignee_id):
        problems.append("The assignee must be a current member of the project to complete the task.")
    return problems
