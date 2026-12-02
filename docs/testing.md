# Testing Strategy
## Project Management Platform

## 1. Objectives
Verify functional correctness, authorization boundaries, data integrity, API contracts, and frontend integration. PBAC is a mandatory high-priority requirement and must receive explicit negative-path coverage.

## 2. Test levels
### Unit tests
- Password hashing and verification utilities.
- JWT creation and validation helpers.
- Policy decisions for projects and tasks.
- Service-level validation such as task completion and assignee membership.

### Repository/integration tests
- Create/read/update/delete operations against an isolated PostgreSQL test database or schema.
- Foreign-key and uniqueness constraints.
- Transaction rollback for failed multi-step operations.
- Filtering, ordering, and pagination queries.

### API tests
Use Pytest and FastAPI's test client to exercise endpoints with authenticated and unauthenticated requests. Test response bodies and status codes, not only internal function calls.

### Frontend checks
The roadmap does not mandate a frontend testing framework. At minimum, perform manual workflow checks for forms, navigation, loading/error/empty states, and permission-sensitive controls. Automated component/E2E tests are optional if time permits.

## 3. Required authentication tests
- Registration succeeds with valid data.
- Duplicate email is rejected.
- Password is not returned in API responses.
- Login succeeds with valid credentials.
- Invalid credentials are rejected without revealing account existence.
- Missing token is rejected on protected routes.
- Invalid signature and expired JWT are rejected.
- Logout clears the client session according to the chosen session design.

## 4. Required PBAC test matrix
| Scenario | Expected result |
|---|---|
| Non-member views project | 403 (or consistently concealed 404) |
| Project member views project | Allowed |
| Non-owner updates project | 403 |
| Owner updates project | Allowed |
| Non-owner deletes project | 403 |
| Owner deletes project | Allowed |
| Project member creates task | Allowed |
| Unrelated user creates task | 403 |
| Non-member views task | 403 (or consistently concealed 404) |
| Task creator updates task | Allowed, subject to validation |
| Assigned user updates task | Allowed, subject to validation |
| Unrelated user updates task | 403 |
| Owner deletes Todo task | Allowed |
| Owner deletes In Progress task | 403 |
| Non-owner deletes Todo task | 403 |
| Task without assignee is completed | Rejected |
| Authorized updater completes valid assigned task | Allowed |

The roadmap explicitly lists the key cases above. Add tests for every policy branch and ensure no frontend-only permission behavior is mistaken for backend enforcement.

## 5. Project tests
- Owner can create project and becomes owner.
- Project list includes owned and joined projects only.
- Member can view project.
- Non-member cannot view project.
- Owner can add/remove members.
- Non-owner cannot add/remove members.
- Duplicate membership is handled consistently.
- Owner cannot remove themselves.
- Project deletion removes dependent records transactionally according to the documented cascade policy.

## 6. Task tests
- Member can create task.
- Creator and assignee are set correctly.
- Invalid status/priority values are rejected.
- Assignee must belong to the project.
- Creator/assignee may update; unrelated users may not.
- Project and creator cannot be changed through update.
- Search matches expected fields.
- Status and priority filters combine correctly.
- Pagination metadata and stable ordering are correct.
- Task list and counts do not leak inaccessible projects.
- Completed-task transition enforces assignee and required-field rules.

## 7. Dashboard tests
- Counts are scoped to the authenticated user.
- Completed and pending counts reconcile with total tasks.
- Active project count follows the documented definition (visible non-deleted projects).
- Users with no projects receive zero counts.

## 8. Security and negative tests
- Attempt mass assignment of `owner_id` and `creator_id`.
- Attempt cross-project task assignment.
- Attempt to access resources by guessing UUIDs.
- Attempt to update a task after losing project membership.
- Ensure exceptions do not reveal SQL, stack traces, secrets, or password hashes.
- Verify CORS allows configured origins only.

## 9. Test data and isolation
Use a dedicated test database or isolated schema. Never run tests against production data. Create fixtures for:
- Owner
- Project member
- Task creator
- Task assignee
- Unrelated user
- Projects with different memberships
- Tasks in each status and priority

Tests should be independent, deterministic, and clean up their data. Avoid depending on a specific test execution order.

## 10. Completion criteria
The assignment is ready for submission when:
- All required authentication tests pass.
- All PBAC cases pass.
- Project/task CRUD tests pass.
- Search/filter/pagination tests pass.
- Migrations apply cleanly to a fresh database.
- Docker Compose startup has been verified.
- No known critical authorization or data-leakage defect remains.

## 11. Test environment (as built)
- `backend/tests` contains the Pytest suite (unit tests for security/policy/settings; API tests for auth, projects, tasks, dashboard, security). Run: `cd backend && pip install -r requirements-dev.txt && pytest`.
- Tests use an **isolated in-memory SQLite database** configured in `tests/conftest.py` (never Neon). The models use portable types (`Uuid`, `DateTime`, `String` + CHECK constraints) and foreign keys are enforced via `PRAGMA foreign_keys=ON`. The identical suite was also run against a real PostgreSQL 16 server by setting `TEST_DATABASE_URL=postgresql+psycopg://…/<name containing "test">` (a guard in `conftest.py` refuses any other database name because tables are dropped between tests). Neon-specific behaviour (TLS, pooled endpoints) is not covered; use a dedicated Neon test branch for that.
- Alembic was verified on SQLite and PostgreSQL 16 (`upgrade head`, `downgrade base`, `upgrade head`, and `alembic check` reports no drift between models and migration).
- Frontend: `npm run lint`, `npm run typecheck` and `npm run build` pass; there is no automated UI test framework (manual workflow checks per section 2).

## 12. Smoke test script (as built)
`backend/scripts/smoke_test.py <base-url>` runs 43 end-to-end checks against a live API (including a member self-assigning, changing status and completing a task) and exits non-zero on any failure. Use it to verify a Neon-backed deployment.
