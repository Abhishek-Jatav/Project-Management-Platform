# Implementation Phases
## Project Management Platform

The sequence below follows the supplied twelve-phase roadmap. The two-day estimate is an aggressive assignment target, not a guarantee. Complete mandatory requirements before bonus work.

## Phase 1 — Project planning and environment setup
**Goal:** Establish the repository and run both applications independently.

Tasks:
- Install Node.js/npm, Python, VS Code, Git, Docker Desktop, and Postman.
- Create `frontend/` and `backend/` folders and the documented backend module layout.
- Initialize Next.js with TypeScript and Tailwind CSS.
- Initialize FastAPI and configure Uvicorn.
- Create environment-variable templates.
- Connect the backend to Neon PostgreSQL.
- Add `.gitignore` and an initial README.

Deliverable: frontend and backend start independently; secrets are not committed.

## Phase 2 — Database design
**Goal:** Implement a normalized relational schema.

Tasks:
- Define `users`, `projects`, `project_members`, and `tasks`.
- Define primary keys, foreign keys, uniqueness, and timestamps.
- Define ownership, membership, task creator, and assignee relationships.
- Add indexes for foreign keys and task filters.
- Configure SQLAlchemy models and Alembic migrations.
- Verify connectivity against Neon.

Deliverable: migrated database with working relationships.

## Phase 3 — Backend architecture
**Goal:** Create the modular FastAPI foundation.

Tasks:
- Configure settings, database sessions, and security utilities.
- Establish API, core, models, schemas, services, repositories, and policies modules.
- Add Pydantic request/response schemas.
- Add consistent error handling and OpenAPI metadata.
- Keep HTTP concerns separate from business logic and persistence.

Deliverable: modular API with database connectivity and generated API documentation.

## Phase 4 — Authentication
**Goal:** Securely register and authenticate users.

Tasks:
- Implement registration and unique-email handling.
- Hash and verify passwords using a mature library.
- Implement login and signed JWT creation.
- Validate token signature and expiry on protected routes.
- Add current-user dependency.
- Implement client-side login/logout and protected route behavior.

Deliverable: working registration/login and protected API access.

## Phase 5 — PBAC authorization (mandatory, highest priority)
**Goal:** Centralize policy evaluation.

Tasks:
- Define the `authorize(user, action, resource)` contract.
- Implement project membership and owner checks.
- Implement task creator/assignee checks.
- Implement Todo + owner task deletion check.
- Implement completion prerequisites.
- Invoke policies from application services.
- Return consistent 403 responses.
- Add focused tests for every policy branch.

Deliverable: centralized, tested PBAC engine. Do not scatter permission logic across route handlers.

## Phase 6 — Project management APIs
**Goal:** Implement project lifecycle and membership operations.

Tasks:
- Create/list/view/update/delete projects.
- Add/remove members.
- Scope list and detail responses to the current user.
- Enforce owner-only mutations and member-only viewing.
- Handle duplicate membership and owner-removal cases.

Deliverable: project module with authorization and tests.

## Phase 7 — Task management APIs
**Goal:** Implement task CRUD and task discovery.

Tasks:
- Create, view, update, and delete tasks.
- Assign tasks to project members.
- Implement status and priority validation.
- Implement completion validation.
- Add search, status filter, priority filter, and pagination.
- Scope every query to accessible projects.
- Test authorization and data-integrity rules.

Deliverable: task module with PBAC checks and query features.

## Phase 8 — Next.js frontend
**Goal:** Build the required user experience.

Tasks:
- Registration and login pages.
- Dashboard summary.
- Project listing and create-project flow.
- Project details and member management.
- Task list and task details/editing.
- Responsive layouts, form validation, loading, error, and empty states.

Deliverable: responsive frontend pages.

## Phase 9 — Frontend/backend integration
**Goal:** Connect all user workflows to the live API.

Tasks:
- Configure Axios base URL and request authentication.
- Integrate registration and login.
- Integrate project and membership APIs.
- Integrate task APIs and filters.
- Render live dashboard data.
- Protect frontend routes.
- Normalize API errors and handle expired sessions.

Deliverable: end-to-end application using Neon-backed data.

## Phase 10 — Testing and error handling
**Goal:** Verify correctness and security.

Tasks:
- Test registration/login and JWT validation.
- Test project and task CRUD.
- Test all PBAC scenarios in `testing.md`.
- Test search, filters, and pagination.
- Test validation, error responses, and database constraints.
- Fix defects before packaging.

Deliverable: automated Pytest suite, especially API tests for authorization boundaries.

## Phase 11 — Docker and CI
**Goal:** Make the application reproducible.

Tasks:
- Add frontend and backend Dockerfiles.
- Add Docker Compose configuration.
- Ensure the backend reads Neon connection details from environment.
- Verify `docker compose up --build`.
- Optional GitHub Actions workflow: install dependencies, run tests, and build images/application.

Deliverable: working containerized startup. CI is a bonus unless explicitly required by the evaluator.

## Phase 12 — Documentation and submission
**Goal:** Package the work for evaluation.

Tasks:
- Complete README with overview, features, stack, architecture, schema, setup, env, Docker, API, PBAC, assumptions, and trade-offs.
- Include migration files, tests, Dockerfiles, Compose file, and `.env.example`.
- Publish source code to GitHub with meaningful commits.
- Provide Swagger/OpenAPI or a Postman collection.
- Verify all submission checklist items.

Deliverable: complete repository ready for review.

## Priority plan
- **P0:** Authentication, PBAC, database, project/task CRUD, frontend integration, Docker and submission files.
- **P1:** Automated tests, filtering, pagination, and validation.
- **P2:** GitHub Actions, drag-and-drop, configurable PBAC, Redis, and WebSockets.

Do not start P2 work until P0 is complete and P1 critical tests pass.

## Suggested two-day schedule
### Day 1 — Backend and core functionality
| Time | Work |
|---|---|
| 9–10 AM | Setup |
| 10–11 AM | Database design |
| 11 AM–1 PM | FastAPI architecture and authentication |
| 1–3 PM | PBAC |
| 3–5 PM | Project APIs |
| 5–7 PM | Task APIs |
| 7–8 PM | Backend tests |

### Day 2 — Frontend and submission
| Time | Work |
|---|---|
| 9–11 AM | Next.js setup and authentication pages |
| 11 AM–1 PM | Dashboard and project pages |
| 1–3 PM | Task pages |
| 3–4 PM | Frontend/backend integration |
| 4–5 PM | Tests and bug fixes |
| 5–6 PM | Docker |
| 6–7 PM | README and GitHub submission |

The schedule is a prioritization aid. If time is constrained, reduce visual polish and bonus scope before weakening PBAC or required workflows.
