import uuid

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import API


def test_dashboard_zero_counts_for_new_user(stranger):
    assert stranger.get("/dashboard/summary").json() == {
        "total_projects": 0, "active_projects": 0, "total_tasks": 0, "completed_tasks": 0, "pending_tasks": 0}


def test_dashboard_counts_scoped_and_reconcile(owner, member, assignee, stranger, project, make_task):
    t1 = make_task(member, assignee_id=assignee.id)
    make_task(member)
    make_task(owner)
    member.put(f"/tasks/{t1['id']}", {"status": "Completed"})
    other = owner.post("/projects", {"name": "Second"}).json()["id"]
    owner.post(f"/projects/{other}/tasks", {"title": "x"})

    s = owner.get("/dashboard/summary").json()
    assert s == {"total_projects": 2, "active_projects": 2, "total_tasks": 4, "completed_tasks": 1, "pending_tasks": 3}
    assert s["completed_tasks"] + s["pending_tasks"] == s["total_tasks"]

    m = member.get("/dashboard/summary").json()          # member only sees the joined project
    assert (m["total_projects"], m["total_tasks"], m["completed_tasks"], m["pending_tasks"]) == (1, 3, 1, 2)

    assert stranger.get("/dashboard/summary").json()["total_tasks"] == 0   # no leakage


def test_dashboard_updates_after_project_delete(owner, project, make_task):
    make_task(owner)
    owner.delete(f"/projects/{project}")
    assert owner.get("/dashboard/summary").json()["total_projects"] == 0


# ---- security & error shape ----------------------------------------------
def test_guessing_uuids_yields_no_data(stranger, project, make_task, member):
    t = make_task(member)
    assert stranger.get(f"/tasks/{t['id']}").status_code == 403
    assert stranger.get(f"/projects/{project}").status_code == 403


def test_error_responses_use_detail_shape_and_no_internal_info(stranger, project):
    r = stranger.get(f"/projects/{project}")
    assert set(r.json()) == {"detail"}
    r = stranger.get(f"/projects/not-a-uuid")
    assert r.status_code == 422


def test_unhandled_exception_returns_safe_500(owner, monkeypatch):
    from app.services import project_service

    def boom(self, user):
        raise RuntimeError("postgresql://user:secret@host/db leaked?")

    monkeypatch.setattr(project_service.ProjectService, "list_for", boom)
    r = owner.get("/projects")
    assert r.status_code == 500
    assert r.json() == {"detail": "Internal server error"}
    assert "secret" not in r.text


def test_cors_only_allows_configured_origin(client):
    ok = client.options(f"{API}/projects", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    bad = client.options(f"{API}/projects", headers={
        "Origin": "http://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers


def test_openapi_available(client):
    r = client.get(f"{API}/openapi.json")
    assert r.status_code == 200 and "/api/v1/projects" in r.json()["paths"]
