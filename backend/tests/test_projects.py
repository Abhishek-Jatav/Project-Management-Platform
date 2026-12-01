import uuid

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models import ProjectMember, Task


def test_owner_creates_project_and_is_owner(owner):
    r = owner.post("/projects", {"name": "Alpha", "description": "x"})
    assert r.status_code == 201
    body = r.json()
    assert body["owner_id"] == owner.id and body["is_owner"] is True
    assert body["owner"]["email"] == owner.email
    assert "password_hash" not in str(body)


def test_owner_id_mass_assignment_ignored(owner, stranger):
    r = owner.post("/projects", {"name": "Alpha", "owner_id": stranger.id})
    assert r.status_code == 201 and r.json()["owner_id"] == owner.id


def test_project_validation(owner):
    assert owner.post("/projects", {"name": ""}).status_code == 422
    assert owner.post("/projects", {"name": "   "}).status_code == 422
    assert owner.post("/projects", {}).status_code == 422


def test_list_includes_owned_and_joined_only(owner, member, stranger, project):
    owner.post("/projects", {"name": "Second"})
    assert len(owner.get("/projects").json()) == 2
    assert [p["id"] for p in member.get("/projects").json()] == [project]
    assert stranger.get("/projects").json() == []


def test_member_and_owner_can_view_non_member_cannot(owner, member, stranger, project):
    assert owner.get(f"/projects/{project}").status_code == 200
    r = member.get(f"/projects/{project}")
    assert r.status_code == 200 and r.json()["is_owner"] is False
    assert len(r.json()["members"]) == 2
    assert stranger.get(f"/projects/{project}").status_code == 403


def test_missing_project_is_404(owner):
    assert owner.get(f"/projects/{uuid.uuid4()}").status_code == 404


def test_only_owner_can_update(owner, member, stranger, project):
    assert owner.put(f"/projects/{project}", {"name": "Renamed"}).json()["name"] == "Renamed"
    assert member.put(f"/projects/{project}", {"name": "Hack"}).status_code == 403
    assert stranger.put(f"/projects/{project}", {"name": "Hack"}).status_code == 403
    assert owner.get(f"/projects/{project}").json()["name"] == "Renamed"


def test_update_cannot_change_owner(owner, member, project):
    r = owner.put(f"/projects/{project}", {"name": "N", "owner_id": member.id})
    assert r.status_code == 200 and r.json()["owner_id"] == owner.id
    assert owner.put(f"/projects/{project}", {"name": None}).status_code == 422


def test_only_owner_can_delete(owner, member, stranger, project):
    assert member.delete(f"/projects/{project}").status_code == 403
    assert stranger.delete(f"/projects/{project}").status_code == 403
    assert owner.delete(f"/projects/{project}").status_code == 204
    assert owner.get(f"/projects/{project}").status_code == 404


def test_delete_cascades_tasks_and_memberships(owner, member, project, make_task):
    make_task(member)
    make_task(owner, title="Second")
    assert owner.delete(f"/projects/{project}").status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Task)) == 0
        assert db.scalar(select(func.count()).select_from(ProjectMember)) == 0


def test_owner_adds_and_removes_members_by_id_and_email(owner, stranger, make_user):
    pid = owner.post("/projects", {"name": "P"}).json()["id"]
    assert stranger.get(f"/projects/{pid}").status_code == 403
    r = owner.post(f"/projects/{pid}/members", {"user_id": stranger.id})
    assert r.status_code == 201 and len(r.json()["members"]) == 1
    assert stranger.get(f"/projects/{pid}").status_code == 200
    other = make_user("Other")
    assert owner.post(f"/projects/{pid}/members", {"email": "OTHER@example.com"}).status_code == 201
    assert other.get(f"/projects/{pid}").status_code == 200
    assert owner.delete(f"/projects/{pid}/members/{stranger.id}").status_code == 200
    assert stranger.get(f"/projects/{pid}").status_code == 403


def test_non_owner_cannot_add_or_remove_members(owner, member, stranger, make_user, project):
    extra = make_user("Extra")
    assert member.post(f"/projects/{project}/members", {"user_id": extra.id}).status_code == 403
    assert stranger.post(f"/projects/{project}/members", {"user_id": extra.id}).status_code == 403
    assert member.delete(f"/projects/{project}/members/{member.id}").status_code == 403
    assert stranger.delete(f"/projects/{project}/members/{member.id}").status_code == 403


def test_duplicate_membership_conflict(owner, member, project):
    assert owner.post(f"/projects/{project}/members", {"user_id": member.id}).status_code == 409
    assert owner.post(f"/projects/{project}/members", {"user_id": owner.id}).status_code == 409  # owner already member


def test_add_member_validation(owner, project):
    assert owner.post(f"/projects/{project}/members", {"user_id": str(uuid.uuid4())}).status_code == 404
    assert owner.post(f"/projects/{project}/members", {"email": "ghost@example.com"}).status_code == 404
    assert owner.post(f"/projects/{project}/members", {}).status_code == 422
    assert owner.post(f"/projects/{project}/members", {"user_id": str(uuid.uuid4()), "email": "a@b.co"}).status_code == 422


def test_owner_cannot_be_removed(owner, project):
    assert owner.delete(f"/projects/{project}/members/{owner.id}").status_code == 422


def test_remove_non_member_404(owner, stranger, project):
    assert owner.delete(f"/projects/{project}/members/{stranger.id}").status_code == 404


def test_removing_member_keeps_assignment_but_revokes_access(owner, member, project, make_task):
    task = make_task(owner, assignee_id=member.id)
    assert owner.delete(f"/projects/{project}/members/{member.id}").status_code == 200
    # assignment retained (rules.md 2.10) ...
    assert owner.get(f"/tasks/{task['id']}").json()["assignee_id"] == member.id
    # ... but the removed user can no longer use task endpoints.
    assert member.get(f"/tasks/{task['id']}").status_code == 403
    assert member.put(f"/tasks/{task['id']}", {"title": "x"}).status_code == 403
    assert member.get(f"/projects/{project}/tasks").status_code == 403
    # Owner created this task, so the owner is authorized to update it and can reassign it.
    r = owner.put(f"/tasks/{task['id']}", {"assignee_id": owner.id})
    assert r.status_code == 200 and r.json()["assignee_id"] == owner.id


def test_owner_not_creator_cannot_update_orphaned_task_but_can_delete_if_todo(owner, member, project, make_task):
    """PBAC table is authoritative: owner has no implicit task-update right (see docs/rules.md)."""
    task = make_task(member, assignee_id=member.id)
    owner.delete(f"/projects/{project}/members/{member.id}")
    assert owner.put(f"/tasks/{task['id']}", {"assignee_id": owner.id}).status_code == 403
    assert owner.delete(f"/tasks/{task['id']}").status_code == 204
