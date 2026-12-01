import uuid


# ---- creation ------------------------------------------------------------
def test_member_creates_task_creator_and_project_set_by_server(member, project, owner, make_task):
    t = make_task(member, creator_id=owner.id, project_id=str(uuid.uuid4()))  # mass assignment attempt
    assert t["creator_id"] == member.id
    assert t["project_id"] == project
    assert t["status"] == "Todo" and t["priority"] == "Medium" and t["assignee_id"] is None


def test_owner_can_create_task(owner, make_task):
    assert make_task(owner)["creator_id"] == owner.id


def test_unrelated_user_cannot_create_task(stranger, project):
    assert stranger.post(f"/projects/{project}/tasks", {"title": "x"}).status_code == 403


def test_create_task_in_missing_project_404(owner):
    assert owner.post(f"/projects/{uuid.uuid4()}/tasks", {"title": "x"}).status_code == 404


def test_task_validation(member, project):
    base = f"/projects/{project}/tasks"
    assert member.post(base, {"title": ""}).status_code == 422
    assert member.post(base, {"title": "   "}).status_code == 422
    assert member.post(base, {"title": "x", "status": "Done"}).status_code == 422
    assert member.post(base, {"title": "x", "priority": "Urgent"}).status_code == 422
    assert member.post(base, {"title": "x", "due_date": "not-a-date"}).status_code == 422
    assert member.post(base, {"title": "x", "due_date": "2026-12-15"}).json()["due_date"] == "2026-12-15"


def test_assignee_must_belong_to_project(member, stranger, project, make_task):
    r = member.post(f"/projects/{project}/tasks", {"title": "x", "assignee_id": stranger.id})
    assert r.status_code == 422
    r = member.post(f"/projects/{project}/tasks", {"title": "x", "assignee_id": str(uuid.uuid4())})
    assert r.status_code == 422


def test_owner_can_be_assignee(owner, member, project, make_task):
    assert make_task(member, assignee_id=owner.id)["assignee_id"] == owner.id


def test_cross_project_assignment_rejected(owner, member, project, make_task):
    other = owner.post("/projects", {"name": "Other"}).json()["id"]   # member not in it
    r = owner.post(f"/projects/{other}/tasks", {"title": "x", "assignee_id": member.id})
    assert r.status_code == 422


# ---- viewing -----------------------------------------------------------
def test_view_task_requires_project_access(member, stranger, make_task):
    t = make_task(member)
    assert member.get(f"/tasks/{t['id']}").status_code == 200
    assert stranger.get(f"/tasks/{t['id']}").status_code == 403
    assert member.get(f"/tasks/{uuid.uuid4()}").status_code == 404


# ---- update ------------------------------------------------------------
def test_creator_and_assignee_can_update_others_cannot(owner, member, assignee, stranger, make_task):
    t = make_task(member, assignee_id=assignee.id)
    tid = t["id"]
    assert member.put(f"/tasks/{tid}", {"title": "By creator"}).status_code == 200
    assert assignee.put(f"/tasks/{tid}", {"title": "By assignee"}).json()["title"] == "By assignee"
    assert owner.put(f"/tasks/{tid}", {"title": "By owner"}).status_code == 403       # owner not creator/assignee
    assert stranger.put(f"/tasks/{tid}", {"title": "By stranger"}).status_code == 403


def test_member_who_is_neither_creator_nor_assignee_cannot_update(member, assignee, make_task):
    t = make_task(member)
    assert assignee.put(f"/tasks/{t['id']}", {"title": "x"}).status_code == 403


def test_update_cannot_change_project_or_creator(member, owner, make_task):
    t = make_task(member)
    other = owner.post("/projects", {"name": "Other"}).json()["id"]
    r = member.put(f"/tasks/{t['id']}", {"title": "y", "project_id": other, "creator_id": owner.id})
    assert r.status_code == 200
    assert r.json()["project_id"] == t["project_id"] and r.json()["creator_id"] == member.id


def test_partial_update_keeps_other_fields_and_null_clears_optional(member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id, description="d", due_date="2026-12-31", priority="High")
    r = member.put(f"/tasks/{t['id']}", {"status": "In Progress"}).json()
    assert r["assignee_id"] == assignee.id and r["priority"] == "High" and r["description"] == "d"
    r = member.put(f"/tasks/{t['id']}", {"assignee_id": None, "due_date": None, "description": None}).json()
    assert r["assignee_id"] is None and r["due_date"] is None and r["description"] is None


def test_update_validation(member, stranger, make_task):
    t = make_task(member)
    for body in ({"title": ""}, {"title": None}, {"status": "Done"}, {"status": None},
                 {"priority": "Urgent"}, {"priority": None}, {"assignee_id": stranger.id}):
        assert member.put(f"/tasks/{t['id']}", body).status_code == 422, body


def test_update_after_losing_membership_denied(owner, member, project, make_task):
    t = make_task(member)
    owner.delete(f"/projects/{project}/members/{member.id}")
    assert member.put(f"/tasks/{t['id']}", {"title": "still me"}).status_code == 403


# ---- completion --------------------------------------------------------
def test_task_without_assignee_cannot_be_completed(member, make_task):
    t = make_task(member)
    r = member.put(f"/tasks/{t['id']}", {"status": "Completed"})
    assert r.status_code == 422 and "assignee" in r.json()["detail"].lower()
    assert member.get(f"/tasks/{t['id']}").json()["status"] == "Todo"


def test_cannot_create_completed_task_without_assignee(member, project):
    assert member.post(f"/projects/{project}/tasks", {"title": "x", "status": "Completed"}).status_code == 422


def test_authorized_updater_completes_assigned_task(member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id)
    assert member.put(f"/tasks/{t['id']}", {"status": "Completed"}).json()["status"] == "Completed"


def test_assignee_completes_directly_and_in_progress_path(member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id)
    assert assignee.put(f"/tasks/{t['id']}", {"status": "In Progress"}).status_code == 200
    assert assignee.put(f"/tasks/{t['id']}", {"status": "Completed"}).status_code == 200


def test_unauthorized_user_cannot_complete(owner, member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id)
    assert owner.put(f"/tasks/{t['id']}", {"status": "Completed"}).status_code == 403   # 403, not 422


def test_completed_task_can_be_reopened(member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id)
    member.put(f"/tasks/{t['id']}", {"status": "Completed"})
    assert member.put(f"/tasks/{t['id']}", {"status": "In Progress"}).json()["status"] == "In Progress"
    member.put(f"/tasks/{t['id']}", {"status": "Completed"})
    assert member.put(f"/tasks/{t['id']}", {"status": "Todo"}).json()["status"] == "Todo"


def test_cannot_unassign_a_completed_task(member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id)
    member.put(f"/tasks/{t['id']}", {"status": "Completed"})
    assert member.put(f"/tasks/{t['id']}", {"assignee_id": None}).status_code == 422


def test_cannot_complete_if_assignee_was_removed_from_project(owner, member, assignee, project, make_task):
    t = make_task(member, assignee_id=assignee.id)
    owner.delete(f"/projects/{project}/members/{assignee.id}")
    assert member.put(f"/tasks/{t['id']}", {"status": "Completed"}).status_code == 422


# ---- delete ------------------------------------------------------------
def test_owner_deletes_todo_task(owner, member, make_task):
    t = make_task(member)
    assert owner.delete(f"/tasks/{t['id']}").status_code == 204
    assert owner.get(f"/tasks/{t['id']}").status_code == 404


def test_owner_cannot_delete_in_progress_or_completed_task(owner, member, assignee, make_task):
    t = make_task(member, assignee_id=assignee.id)
    member.put(f"/tasks/{t['id']}", {"status": "In Progress"})
    assert owner.delete(f"/tasks/{t['id']}").status_code == 403
    member.put(f"/tasks/{t['id']}", {"status": "Completed"})
    assert owner.delete(f"/tasks/{t['id']}").status_code == 403


def test_non_owner_cannot_delete_todo_task(member, assignee, stranger, make_task):
    t = make_task(member, assignee_id=assignee.id)
    for actor in (member, assignee, stranger):    # creator and assignee are not owners
        assert actor.delete(f"/tasks/{t['id']}").status_code == 403


# ---- search / filter / pagination -----------------------------------------
def _seed(member, assignee, make_task):
    make_task(member, title="Login page", priority="High")
    make_task(member, title="Signup form", priority="Low", description="includes login link")
    make_task(member, title="Logout button", priority="High", assignee_id=assignee.id, status="In Progress")
    make_task(member, title="Database 100% setup", priority="Medium")
    make_task(member, title="Database_x setup", priority="Medium")


def test_search_matches_title_and_description_case_insensitive(member, assignee, project, make_task):
    _seed(member, assignee, make_task)
    r = member.get(f"/projects/{project}/tasks", params={"q": "LOGIN"}).json()
    assert {t["title"] for t in r["items"]} == {"Login page", "Signup form"}
    assert r["total"] == 2


def test_search_treats_wildcards_literally(member, assignee, project, make_task):
    _seed(member, assignee, make_task)
    assert member.get(f"/projects/{project}/tasks", params={"q": "%"}).json()["total"] == 1
    assert member.get(f"/projects/{project}/tasks", params={"q": "_x"}).json()["total"] == 1


def test_status_priority_filters_combine(member, assignee, project, make_task):
    _seed(member, assignee, make_task)
    g = lambda **p: member.get(f"/projects/{project}/tasks", params=p).json()
    assert g(priority="High")["total"] == 2
    assert g(status="In Progress")["total"] == 1
    assert g(status="In Progress", priority="High")["total"] == 1
    assert g(status="Todo", priority="High")["total"] == 1
    assert g(q="logo", priority="High")["total"] == 1
    assert g(status="Completed")["total"] == 0


def test_invalid_filter_and_pagination_params(member, project):
    base = f"/projects/{project}/tasks"
    assert member.get(base, params={"status": "Nope"}).status_code == 422
    assert member.get(base, params={"priority": "Nope"}).status_code == 422
    assert member.get(base, params={"page": 0}).status_code == 422
    assert member.get(base, params={"page_size": 0}).status_code == 422
    assert member.get(base, params={"page_size": 101}).status_code == 422


def test_pagination_metadata_and_stable_ordering(member, project, make_task):
    for i in range(7):
        make_task(member, title=f"T{i}")
    p1 = member.get(f"/projects/{project}/tasks", params={"page": 1, "page_size": 3}).json()
    p2 = member.get(f"/projects/{project}/tasks", params={"page": 2, "page_size": 3}).json()
    p3 = member.get(f"/projects/{project}/tasks", params={"page": 3, "page_size": 3}).json()
    assert (p1["page"], p1["page_size"], p1["total"]) == (1, 3, 7)
    assert [len(p["items"]) for p in (p1, p2, p3)] == [3, 3, 1]
    ids = [t["id"] for p in (p1, p2, p3) for t in p["items"]]
    assert len(set(ids)) == 7                                   # no overlap, no gaps
    again = member.get(f"/projects/{project}/tasks", params={"page": 1, "page_size": 3}).json()
    assert [t["id"] for t in again["items"]] == [t["id"] for t in p1["items"]]   # deterministic
    assert member.get(f"/projects/{project}/tasks", params={"page": 9}).json()["items"] == []


def test_listing_requires_project_access_and_does_not_leak(member, stranger, project, make_task):
    make_task(member)
    assert stranger.get(f"/projects/{project}/tasks").status_code == 403
    assert stranger.get(f"/projects/{project}/tasks", params={"q": "login"}).status_code == 403


def test_resubmitting_unchanged_former_member_assignee_is_allowed(owner, member, assignee, project, make_task):
    t = make_task(member, assignee_id=assignee.id)
    owner.delete(f"/projects/{project}/members/{assignee.id}")
    r = member.put(f"/tasks/{t['id']}", {"title": "Renamed", "assignee_id": assignee.id})   # unchanged assignee
    assert r.status_code == 200 and r.json()["assignee_id"] == assignee.id
    assert member.put(f"/tasks/{t['id']}", {"assignee_id": str(uuid.uuid4())}).status_code == 422  # changed -> validated
