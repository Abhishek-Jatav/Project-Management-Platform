"""Assignee (a project member who is not the creator) can change status and complete the task."""
from tests.conftest import API


def test_assignee_can_change_status_and_complete(owner, assignee, project, make_task):
    task = make_task(owner, assignee_id=assignee.id)
    tid = task["id"]

    r = assignee.put(f"/tasks/{tid}", {"status": "In Progress"})
    assert r.status_code == 200 and r.json()["status"] == "In Progress"

    r = assignee.put(f"/tasks/{tid}", {"status": "Completed"})
    assert r.status_code == 200 and r.json()["status"] == "Completed"


def test_non_assignee_member_cannot_change_status(owner, member, assignee, project, make_task):
    task = make_task(owner, assignee_id=assignee.id)
    r = member.put(f"/tasks/{task['id']}", {"status": "Completed"})
    assert r.status_code == 403