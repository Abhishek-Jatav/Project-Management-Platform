# REST API Specification
## Project Management Platform

**Base path:** `/api/v1` (recommended convention; the supplied roadmap does not prescribe a version prefix).  
**Content type:** `application/json`  
**Authentication:** Bearer JWT for protected endpoints.

## 1. Conventions
- Use UUID identifiers.
- Use ISO 8601 timestamps; store timestamps in UTC.
- Derive current user identity from the validated JWT.
- Never accept client-provided `owner_id` or `creator_id` as trusted identity.
- All project/task queries must be scoped to resources the caller may access.
- Exact response field names may be refined during implementation, but must remain consistent across schemas, frontend types, and README.

## 2. Authentication endpoints
| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/auth/register` | No | Register user |
| POST | `/auth/login` | No | Authenticate and issue JWT |
| POST | `/auth/logout` | Yes | Client/session logout acknowledgement |

Suggested registration request:
```json
{
  "name": "Alex",
  "email": "alex@example.com",
  "password": "example-password"
}
```
Suggested login request:
```json
{
  "email": "alex@example.com",
  "password": "example-password"
}
```
Login returns an access token and token type. If using stateless JWT without a revocation store, logout clears the client session; it does not invalidate the token server-side.

## 3. Project endpoints
| Method | Path | Auth | Permission |
|---|---|---|---|
| POST | `/projects` | Yes | Authenticated user creates and becomes owner |
| GET | `/projects` | Yes | List projects where user is owner/member |
| GET | `/projects/{project_id}` | Yes | Project owner/member |
| PUT | `/projects/{project_id}` | Yes | Project owner |
| DELETE | `/projects/{project_id}` | Yes | Project owner |
| POST | `/projects/{project_id}/members` | Yes | Project owner |
| DELETE | `/projects/{project_id}/members/{user_id}` | Yes | Project owner; owner cannot be removed |

Suggested create request:
```json
{
  "name": "Website Redesign",
  "description": "Plan and deliver the new website"
}
```
The backend sets `owner_id` from the current authenticated user. The owner is implicitly a member for policy evaluation. Listing should return only accessible projects.

Member-add request:
```json
{
  "user_id": "00000000-0000-0000-0000-000000000000"
}
```
The target user must exist. Duplicate membership should return a conflict or an idempotent success; choose one behavior and document it. The baseline recommends `409 Conflict` for duplicate insertion.

## 4. Task endpoints
| Method | Path | Auth | Permission |
|---|---|---|---|
| POST | `/projects/{project_id}/tasks` | Yes | Project member/owner |
| GET | `/projects/{project_id}/tasks` | Yes | Project member/owner |
| GET | `/tasks/{task_id}` | Yes | Access to parent project |
| PUT | `/tasks/{task_id}` | Yes | Task creator or assignee, plus project access |
| DELETE | `/tasks/{task_id}` | Yes | Project owner and task status `Todo` |

Suggested task creation request:
```json
{
  "title": "Build login page",
  "description": "Implement the sign-in screen",
  "assignee_id": null,
  "priority": "High",
  "status": "Todo",
  "due_date": "2026-12-15"
}
```
The backend sets `creator_id` and `project_id`; clients cannot override them.

Suggested update fields:
- `title`
- `description`
- `assignee_id`
- `priority`
- `status`
- `due_date`

Do not allow changes to `project_id`, `creator_id`, or task identity through the ordinary update endpoint. If task reassignment is allowed, validate the new assignee is a member of the same project.

## 5. Search, filtering, and pagination
The project task-list endpoint supports:
- `q`: optional text search against task title and, if desired, description.
- `status`: optional `Todo`, `In Progress`, or `Completed`.
- `priority`: optional `Low`, `Medium`, or `High`.
- `page`: one-based page number; default `1`.
- `page_size`: default `20`, with a bounded maximum such as `100`.

Example:
`GET /api/v1/projects/{project_id}/tasks?q=login&status=In%20Progress&priority=High&page=1&page_size=20`

Return a stable ordering, for example newest-created first with ID as a tie-breaker. Include pagination metadata such as `items`, `page`, `page_size`, and `total`.

## 6. Dashboard endpoint
| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/dashboard/summary` | Yes | Return user-scoped counts |

Suggested response:
```json
{
  "total_projects": 3,
  "active_projects": 3,
  "total_tasks": 18,
  "completed_tasks": 7,
  "pending_tasks": 11
}
```
`active_projects` equals visible non-deleted projects because no project status field is defined in the baseline schema.

## 7. Data contracts
### Project
- `id`: UUID
- `name`: non-empty string
- `description`: nullable string
- `owner_id`: UUID
- `created_at`, `updated_at`: timestamps

### Task
- `id`: UUID
- `project_id`: UUID
- `title`: non-empty string
- `description`: nullable string
- `creator_id`: UUID
- `assignee_id`: nullable UUID
- `status`: `Todo | In Progress | Completed`
- `priority`: `Low | Medium | High`
- `due_date`: nullable date
- `created_at`, `updated_at`: timestamps

## 8. Error response convention
Recommended consistent shape:
```json
{
  "detail": "You do not have permission to perform this action."
}
```
Status codes:
- `400`: malformed request or invalid operation where not covered by validation.
- `401`: missing/invalid/expired token.
- `403`: authenticated but not authorized.
- `404`: resource not found (or intentionally concealed).
- `409`: duplicate email/membership or conflicting state.
- `422`: schema or business-rule validation failure.
- `500`: unexpected server error.

FastAPI's default validation envelope may be retained or normalized, but document the selected contract and use it consistently.

## 9. OpenAPI and compatibility
FastAPI should generate OpenAPI documentation. Keep route names, Pydantic schemas, frontend TypeScript types, and README examples aligned. This specification describes the required contract; exact implementation details should be finalized before frontend integration.

## 10. Implementation notes (as built)
These choices fill gaps the baseline left open; they are implemented and tested.
- **Extra endpoints:** `GET /auth/me` (current user, used by the frontend to restore a session) and `GET /health` (unversioned; readiness incl. database check, returns 503 if the DB is down).
- **Add member:** `POST /projects/{id}/members` accepts exactly one of `user_id` (documented contract) or `email` (used by the UI, since users do not know each other's UUIDs). Unknown user → `404`; already a member (including the owner) → `409`. Success returns `201` with the updated project detail. A project owner can therefore confirm whether an e-mail is registered; this is accepted for the assignment scope.
- **Remove member:** returns `200` with the updated project detail; removing the owner → `422`; target not a member → `404`.
- **Project responses:** `POST/GET/PUT /projects…` return `ProjectDetail` (owner, members, `is_owner`); `GET /projects` returns the lighter `ProjectOut` list.
- **Non-member access:** consistently `403` for an existing resource the caller cannot access, `404` only when the resource does not exist.
- **Task update (`PUT`)** is a partial update: omitted fields are untouched, an explicit `null` clears `description`, `assignee_id` and `due_date`; `title`, `status` and `priority` cannot be null (`422`).
- **Validation envelope:** FastAPI's default `422` envelope (`detail` = list of `{loc, msg, type}`) is retained for schema errors; business-rule errors use `{"detail": "<message>"}`.
- **Full machine-readable contract:** `docs/openapi.json` (also served live at `/api/v1/openapi.json` and `/docs`).
