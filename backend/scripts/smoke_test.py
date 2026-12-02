"""End-to-end smoke test against a RUNNING API (e.g. your Neon-backed instance).

    python scripts/smoke_test.py                       # defaults to http://localhost:8000
    python scripts/smoke_test.py http://localhost:8000

Creates three throw-away users (random e-mails) and one project, walks through the main flows
(auth, project, members, tasks, status changes, completion rule, PBAC, search/pagination, dashboard)
and prints PASS/FAIL per step. Test data is left in the database (users cannot be deleted via the API);
the project it creates is deleted at the end.
"""
import sys
import uuid

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
API = f"{BASE}/api/v1"
PASSWORD = "SmokeTest-pass-123"
failures = 0


def check(label: str, cond: bool, extra: str = "") -> None:
    global failures
    print(f"  [{'PASS' if cond else 'FAIL'}] {label}" + (f"  ({extra})" if (extra and not cond) else ""))
    failures += 0 if cond else 1


class User:
    def __init__(self, name: str):
        self.name = name
        self.email = f"{name.lower()}.{uuid.uuid4().hex[:8]}@example.com"
        self.c = httpx.Client(base_url=API, timeout=30)
        r = self.c.post("/auth/register", json={"name": name, "email": self.email, "password": PASSWORD})
        assert r.status_code == 201, f"register failed: {r.status_code} {r.text}"
        self.id = r.json()["id"]
        r = self.c.post("/auth/login", json={"email": self.email, "password": PASSWORD})
        assert r.status_code == 200, f"login failed: {r.status_code} {r.text}"
        self.c.headers["Authorization"] = f"Bearer {r.json()['access_token']}"


def main() -> int:
    print(f"Smoke test against {BASE}")
    try:
        h = httpx.get(f"{BASE}/health", timeout=30)
    except httpx.HTTPError as exc:
        print(f"  [FAIL] cannot reach {BASE} ({type(exc).__name__}). Is the backend running?")
        return 1
    check("health: API up and database reachable", h.status_code == 200 and h.json().get("database") == "up", h.text)
    if h.status_code != 200:
        return 1

    print("\n1. Authentication")
    alice, bob, carol = User("Alice"), User("Bob"), User("Carol")
    check("three users registered and logged in", True)
    dup = httpx.post(f"{API}/auth/register", json={"name": "A", "email": alice.email, "password": PASSWORD})
    check("duplicate e-mail rejected (409)", dup.status_code == 409, dup.text)
    bad = httpx.post(f"{API}/auth/login", json={"email": alice.email, "password": "wrong-password"})
    check("wrong password rejected (401)", bad.status_code == 401, bad.text)
    check("protected route without token rejected (401)", httpx.get(f"{API}/projects").status_code == 401)
    check("/auth/me returns the logged-in user", alice.c.get("/auth/me").json()["email"] == alice.email)

    print("\n2. Projects & members")
    r = alice.c.post("/projects", json={"name": "Smoke Project", "description": "created by smoke test"})
    check("owner creates project (201)", r.status_code == 201, r.text)
    pid = r.json()["id"]
    check("non-member cannot view project (403)", bob.c.get(f"/projects/{pid}").status_code == 403)
    check("non-member cannot create task (403)", bob.c.post(f"/projects/{pid}/tasks", json={"title": "x"}).status_code == 403)
    r = alice.c.post(f"/projects/{pid}/members", json={"email": bob.email})
    check("owner adds Bob by e-mail (201)", r.status_code == 201, r.text)
    check("duplicate membership rejected (409)", alice.c.post(f"/projects/{pid}/members", json={"user_id": bob.id}).status_code == 409)
    check("member can view project", bob.c.get(f"/projects/{pid}").status_code == 200)
    check("member cannot update project (403)", bob.c.put(f"/projects/{pid}", json={"name": "hack"}).status_code == 403)
    check("member cannot add members (403)", bob.c.post(f"/projects/{pid}/members", json={"user_id": carol.id}).status_code == 403)
    check("project listed for Bob", pid in [p["id"] for p in bob.c.get("/projects").json()])
    check("project hidden from Carol", pid not in [p["id"] for p in carol.c.get("/projects").json()])
    check("owner updates project", alice.c.put(f"/projects/{pid}", json={"name": "Smoke Project v2"}).json()["name"] == "Smoke Project v2")

    print("\n3. Tasks, status changes and completion rule")
    r = bob.c.post(f"/projects/{pid}/tasks", json={"title": "Bob's task", "priority": "High"})
    check("member creates task (201)", r.status_code == 201, r.text)
    t = r.json()
    check("creator set to Bob, status Todo", t["creator_id"] == bob.id and t["status"] == "Todo")
    r = bob.c.put(f"/tasks/{t['id']}", json={"status": "Completed"})
    check("cannot complete without assignee (422)", r.status_code == 422, r.text)
    r = bob.c.put(f"/tasks/{t['id']}", json={"assignee_id": carol.id})
    check("cannot assign a non-member (422)", r.status_code == 422, r.text)
    r = bob.c.put(f"/tasks/{t['id']}", json={"assignee_id": bob.id, "status": "In Progress"})
    check("member assigns self and moves to In Progress", r.status_code == 200 and r.json()["status"] == "In Progress", r.text)
    check("owner (not creator/assignee) cannot update task (403)", alice.c.put(f"/tasks/{t['id']}", json={"title": "x"}).status_code == 403)
    check("non-member cannot view task (403)", carol.c.get(f"/tasks/{t['id']}").status_code == 403)
    r = bob.c.put(f"/tasks/{t['id']}", json={"status": "Completed"})
    check("assignee completes task", r.status_code == 200 and r.json()["status"] == "Completed", r.text)
    check("owner cannot delete a Completed task (403)", alice.c.delete(f"/tasks/{t['id']}").status_code == 403)
    r = bob.c.put(f"/tasks/{t['id']}", json={"status": "Todo"})
    check("task can be reopened to Todo", r.status_code == 200 and r.json()["status"] == "Todo", r.text)
    check("member cannot delete task (403)", bob.c.delete(f"/tasks/{t['id']}").status_code == 403)
    check("owner deletes Todo task (204)", alice.c.delete(f"/tasks/{t['id']}").status_code == 204)
    check("deleted task is gone (404)", alice.c.get(f"/tasks/{t['id']}").status_code == 404)

    print("\n4. Search, filters, pagination")
    for i in range(12):
        alice.c.post(f"/projects/{pid}/tasks", json={"title": f"Task {i:02d}", "priority": "Low" if i % 2 else "High",
                                                      "description": "needle" if i == 3 else None})
    p1 = alice.c.get(f"/projects/{pid}/tasks", params={"page": 1, "page_size": 5}).json()
    p3 = alice.c.get(f"/projects/{pid}/tasks", params={"page": 3, "page_size": 5}).json()
    check("pagination: total 12, page 1 has 5, page 3 has 2", p1["total"] == 12 and len(p1["items"]) == 5 and len(p3["items"]) == 2)
    check("search finds task by description", alice.c.get(f"/projects/{pid}/tasks", params={"q": "NEEDLE"}).json()["total"] == 1)
    check("priority filter", alice.c.get(f"/projects/{pid}/tasks", params={"priority": "High"}).json()["total"] == 6)
    check("status filter", alice.c.get(f"/projects/{pid}/tasks", params={"status": "Completed"}).json()["total"] == 0)

    print("\n5. Dashboard")
    s = alice.c.get("/dashboard/summary").json()
    check("owner counts: 1 project, 12 tasks, 0 completed, 12 pending",
          (s["total_projects"], s["total_tasks"], s["completed_tasks"], s["pending_tasks"]) == (1, 12, 0, 12), str(s))
    check("outsider sees zero", carol.c.get("/dashboard/summary").json()["total_tasks"] == 0)

    print("\n6. Member removal and project deletion")
    check("owner removes Bob", alice.c.delete(f"/projects/{pid}/members/{bob.id}").status_code == 200)
    check("removed member loses access (403)", bob.c.get(f"/projects/{pid}").status_code == 403)
    check("member cannot delete project (403)", bob.c.delete(f"/projects/{pid}").status_code == 403)
    check("owner deletes project with its tasks (204)", alice.c.delete(f"/projects/{pid}").status_code == 204)
    check("project is gone (404)", alice.c.get(f"/projects/{pid}").status_code == 404)

    print(f"\n{'ALL CHECKS PASSED' if failures == 0 else f'{failures} CHECK(S) FAILED'}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
