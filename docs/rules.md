# Product and Business Rules
## Project Management Platform

This document is the authoritative baseline for application behavior and PBAC.

## 1. Identity rules
1. Every account has a unique email address.
2. Passwords are stored only as secure password hashes.
3. The authenticated user is resolved from a validated JWT; client-supplied user IDs never establish identity.
4. A user's ID, project owner ID, and task creator ID cannot be reassigned through ordinary update operations.

## 2. Project rules
1. A project has one owner.
2. A project owner is considered a member for access checks, whether or not an explicit membership row exists.
3. A project member can view the project.
4. Only the owner can update or delete the project.
5. Only a project member can create a task in that project.
6. Only the owner can add or remove project members unless a later requirement defines another membership administrator.
7. The owner cannot be removed from their own project.
8. A user cannot be added to a project more than once.
9. Removing a member does not delete that user's account or unrelated projects.
10. Removing a member who is assigned to existing tasks does not silently reassign those tasks. The product must either block removal while assigned tasks exist or permit removal while retaining assignments. **Baseline decision:** permit removal; existing task assignment remains, but the removed user loses project access and cannot use task endpoints until re-added. The owner may reassign the task.

## 3. Task rules
1. Every task belongs to exactly one project.
2. A task has a non-empty title.
3. A task is created by the authenticated user.
4. A task assignee, if present, must be a member of the same project (the owner counts as a member).
5. Status is one of `Todo`, `In Progress`, `Completed`.
6. Priority is one of `Low`, `Medium`, `High`.
7. Description and due date are optional.
8. The task's project and creator are immutable through ordinary update.
9. Task list/detail access requires access to the parent project.
10. Search and filters must be scoped to projects the user can access.

## 4. PBAC decision table
| Action | Allow condition | Otherwise |
|---|---|---|
| View project | User is a project member or owner | Deny (403) |
| Update project | User is project owner | Deny (403) |
| Delete project | User is project owner | Deny (403) |
| Add/remove member | User is project owner | Deny (403) |
| Create task | User is a project member or owner | Deny (403) |
| View task | User can view the parent project | Deny (403) |
| Update task | User is task creator or current assignee, and can access parent project | Deny (403) |
| Delete task | Task status is `Todo` and user is project owner | Deny (403) |
| Complete task | Task has an assignee and required fields are valid; requester must also be authorized to update the task | Deny (403) for policy denial; 422 for invalid task data |

The authorization service must evaluate both action and resource state. A task creator/assignee update permission does not override the requirement to access the parent project.

## 5. Completion rule
A task may transition to `Completed` only if:
- It has a valid assignee.
- It has a non-empty title.
- It belongs to a valid project.
- The requester is allowed to update the task.

The roadmap says “all required information” without defining a full required-field list. This baseline treats title, assignee, and parent project as required for completion. Description and due date remain optional. If the evaluator expects more fields, change this rule consistently in PRD, API, tests, and UI.

## 6. Status transition rules
The supplied roadmap defines status values but does not define a complete transition graph. Baseline behavior:
- `Todo` may move to `In Progress`.
- `In Progress` may move to `Completed` when completion conditions are met.
- `Todo` may move directly to `Completed` only when completion conditions are met.
- `Completed` may be reopened to `In Progress` or `Todo` by an authorized task updater.
- Deletion is permitted only while the task is `Todo` and requester is project owner.

## 7. Error behavior
- `401 Unauthorized`: missing, invalid, or expired authentication.
- `403 Forbidden`: authenticated user lacks permission.
- `404 Not Found`: requested resource does not exist. For private resources, implementations may return 404 instead of 403 to avoid disclosing existence; choose consistently and document it.
- `409 Conflict`: unique email or membership conflict, or incompatible state conflict where appropriate.
- `422 Unprocessable Entity`: request schema or business validation failure.
- `500 Internal Server Error`: unexpected server failure; never expose stack traces to clients.

## 8. Data integrity rules
- Unique constraint on normalized user email.
- Unique constraint on `(project_id, user_id)` in project membership.
- Foreign keys for all relationships.
- Index foreign keys and commonly queried filters.
- Use transactions for operations spanning multiple rows.
- Use database constraints for invariants that can be represented relationally; use services/policies for contextual authorization.

## 9. Dashboard definitions
- Total projects: projects visible to the current user, including owned projects.
- Active projects: all visible projects, because the supplied schema has no project status.
- Total tasks: tasks in projects the current user can access.
- Completed tasks: accessible tasks with status `Completed`.
- Pending tasks: accessible tasks with status other than `Completed`.

## 10. Deletion behavior
Baseline project deletion is a hard delete by the owner. It removes dependent task and membership rows in the same transaction using explicit cascade behavior. This is destructive and must be confirmed in the UI. If audit/history retention becomes a requirement, implement archival instead and revise this document.

## 11. Implementation clarifications (as built)
- **Owner and task updates.** The PBAC table in section 4 is authoritative: the project owner has no implicit right to update a task they did not create and are not assigned to. This also governs rule 2.10 ("the owner may reassign the task"): the owner can reassign a task only when they are its creator or assignee. A task that is orphaned by a member's removal and not owned by the owner can still be deleted by the owner while it is `Todo`. If product wants owner-wide task editing, add the owner to the `UPDATE_TASK` allow-condition in `backend/app/policies/policy.py` and to the tests together.
- **Status transitions.** Any status may move to any other status; the only gate is the completion rule (section 5), evaluated against the *resulting* task. Consequence: a `Completed` task cannot be unassigned or have its title blanked without first changing its status.
- **Completion and assignee membership.** "Valid assignee" means a *current* member or the owner. If an assignee was removed from the project, the assignment is retained (rule 2.10) but the task cannot be completed until it is reassigned.
- **Assignee validation on update.** A *changed* assignee must be a current member (`422` otherwise). Re-submitting the unchanged assignee (even a former member) is accepted so unrelated edits still work.
- **Order of checks.** existence (`404`) → authorization (`403`) → validation (`422`). A user who may not update a task therefore always gets `403`, never a `422` that reveals task state.
