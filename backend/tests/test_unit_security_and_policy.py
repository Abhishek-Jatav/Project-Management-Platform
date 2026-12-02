import uuid
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import Settings, get_settings
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.policies import Action, ProjectResource, TaskResource, authorize, completion_problems


class U:
    def __init__(self):
        self.id = uuid.uuid4()


def make_ctx(owner, members=(), creator=None, assignee=None, status="Todo"):
    project = ProjectResource(uuid.uuid4(), owner.id, frozenset(m.id for m in members))
    task = TaskResource(project, (creator or owner).id, assignee.id if assignee else None, status)
    return project, task


# ---- password & JWT --------------------------------------------------
def test_password_hash_is_not_plaintext_and_verifies():
    h = hash_password("s3cret-pass")
    assert h != "s3cret-pass" and verify_password("s3cret-pass", h)
    assert not verify_password("wrong", h)


def test_jwt_roundtrip():
    uid = uuid.uuid4()
    assert decode_access_token(create_access_token(uid)) == uid


def test_jwt_invalid_signature_rejected():
    s = get_settings()
    bad = jwt.encode({"sub": str(uuid.uuid4()), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                     "another-secret-another-secret", algorithm=s.JWT_ALGORITHM)
    assert decode_access_token(bad) is None


def test_jwt_expired_rejected():
    s = get_settings()
    expired = jwt.encode({"sub": str(uuid.uuid4()), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
                         s.JWT_SECRET_KEY, algorithm=s.JWT_ALGORITHM)
    assert decode_access_token(expired) is None


def test_jwt_missing_claims_and_garbage_rejected():
    s = get_settings()
    no_exp = jwt.encode({"sub": str(uuid.uuid4())}, s.JWT_SECRET_KEY, algorithm=s.JWT_ALGORITHM)
    assert decode_access_token(no_exp) is None
    assert decode_access_token("not-a-jwt") is None


def test_jwt_alg_none_rejected():
    forged = jwt.encode({"sub": str(uuid.uuid4()), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
                        key=None, algorithm="none")
    assert decode_access_token(forged) is None


# ---- settings validation ----------------------------------------------
def _settings(**over):
    base = dict(APP_ENV="test", DATABASE_URL="sqlite://", JWT_SECRET_KEY="x" * 20,
                ACCESS_TOKEN_EXPIRE_MINUTES=30, CORS_ORIGINS="http://localhost:3000")
    base.update(over)
    return Settings(_env_file=None, **base)


@pytest.mark.parametrize("over", [
    {"JWT_SECRET_KEY": "short"}, {"CORS_ORIGINS": "*"}, {"CORS_ORIGINS": "localhost:3000"},
    {"ACCESS_TOKEN_EXPIRE_MINUTES": 0}, {"JWT_ALGORITHM": "none"}, {"APP_ENV": "staging"},
])
def test_settings_reject_invalid_values(over):
    with pytest.raises(Exception):
        _settings(**over)


def test_settings_valid():
    assert _settings().cors_origin_list == ["http://localhost:3000"]


# ---- policy: projects -------------------------------------------------
def test_policy_project_view_member_owner_and_stranger():
    o, m, s = U(), U(), U()
    p, _ = make_ctx(o, [m])
    assert authorize(o, Action.VIEW_PROJECT, p).allowed       # implicit owner membership
    assert authorize(m, Action.VIEW_PROJECT, p).allowed
    assert not authorize(s, Action.VIEW_PROJECT, p).allowed


@pytest.mark.parametrize("action", [Action.UPDATE_PROJECT, Action.DELETE_PROJECT, Action.MANAGE_MEMBERS])
def test_policy_project_owner_only_actions(action):
    o, m, s = U(), U(), U()
    p, _ = make_ctx(o, [m])
    assert authorize(o, action, p).allowed
    assert not authorize(m, action, p).allowed
    assert not authorize(s, action, p).allowed


def test_policy_create_task_requires_membership():
    o, m, s = U(), U(), U()
    p, _ = make_ctx(o, [m])
    assert authorize(o, Action.CREATE_TASK, p).allowed
    assert authorize(m, Action.CREATE_TASK, p).allowed
    assert not authorize(s, Action.CREATE_TASK, p).allowed


# ---- policy: tasks ----------------------------------------------------
def test_policy_task_view_requires_project_access():
    o, m, s = U(), U(), U()
    _, t = make_ctx(o, [m])
    assert authorize(m, Action.VIEW_TASK, t).allowed
    assert not authorize(s, Action.VIEW_TASK, t).allowed


def test_policy_task_update_creator_assignee_only():
    o, creator, assignee, other_member, s = U(), U(), U(), U(), U()
    _, t = make_ctx(o, [creator, assignee, other_member], creator=creator, assignee=assignee)
    assert authorize(creator, Action.UPDATE_TASK, t).allowed
    assert authorize(assignee, Action.UPDATE_TASK, t).allowed
    assert not authorize(other_member, Action.UPDATE_TASK, t).allowed
    assert not authorize(o, Action.UPDATE_TASK, t).allowed   # owner is not creator/assignee here
    assert not authorize(s, Action.UPDATE_TASK, t).allowed


def test_policy_creator_without_project_access_is_denied():
    """Creator/assignee relationship never overrides the need for project access."""
    o, creator = U(), U()
    _, t = make_ctx(o, [], creator=creator)  # creator removed from project
    assert not authorize(creator, Action.UPDATE_TASK, t).allowed


def test_policy_task_delete_owner_and_todo_only():
    o, m = U(), U()
    for status, expected in [("Todo", True), ("In Progress", False), ("Completed", False)]:
        _, t = make_ctx(o, [m], creator=m, status=status)
        assert authorize(o, Action.DELETE_TASK, t).allowed is expected
        assert not authorize(m, Action.DELETE_TASK, t).allowed   # creator but not owner


# ---- completion -------------------------------------------------------
def test_completion_requires_assignee_title_and_member_assignee():
    o, m, outsider = U(), U(), U()
    p, _ = make_ctx(o, [m])
    assert completion_problems(title="x", assignee_id=m.id, project=p) == []
    assert completion_problems(title="x", assignee_id=o.id, project=p) == []   # owner counts as member
    assert completion_problems(title="x", assignee_id=None, project=p)
    assert completion_problems(title="  ", assignee_id=m.id, project=p)
    assert completion_problems(title="x", assignee_id=m.id, project=None)
    assert completion_problems(title="x", assignee_id=outsider.id, project=p)


@pytest.mark.parametrize("given", [
    "postgresql://u:p@ep-x-pooler.c-8.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
    "postgres://u:p@host/db",
    "postgresql+psycopg://u:p@host/db",
])
def test_settings_normalizes_postgres_url_to_psycopg3(given):
    url = _settings(DATABASE_URL=given).DATABASE_URL
    assert url.startswith("postgresql+psycopg://")
    assert url.endswith(given.split("://", 1)[1])
