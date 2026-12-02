# Project Management Platform

A Jira/Trello-inspired web app: users register, create projects, manage members, create/assign tasks, track status and priority, search/filter tasks, and see dashboard counts. Authorization is **centralized, policy-based (PBAC)** and enforced in the backend.

**Stack:** Next.js 14 (TypeScript, Tailwind, Axios, React Hook Form, Zod) · FastAPI · SQLAlchemy 2 + Psycopg 3 · Alembic · Neon PostgreSQL · Pytest · Docker Compose · GitHub Actions.

## Features
- Register / login (bcrypt password hashes, signed JWT access tokens), protected API and routes
- Projects: CRUD (owner-only mutations), member add/remove, scoped listing
- Tasks: CRUD, assignment to project members, status (`Todo`, `In Progress`, `Completed`), priority (`Low`, `Medium`, `High`), due date
- Search, status/priority filters, pagination (filters kept in the URL)
- Dashboard: total / active / completed / pending counts, scoped to the signed-in user
- Accessible, responsive UI with loading, empty and error states

## Repository layout
```
backend/    FastAPI app (api, core, models, schemas, services, repositories, policies), alembic/, tests/
frontend/   Next.js app (app/, components/, features/, lib/, types/)
docs/       The 12 specification documents (+ openapi.json)
docker-compose.yml   .github/workflows/ci.yml
backend/.env.example   frontend/.env.example   (separate env files; copy each to `.env`)
```

## Quick start (Docker + Neon)
1. Create a Neon project/database and copy its connection string.
2. Create the two env files:
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```
   Then edit **`backend/.env`**:
   - `DATABASE_URL` — paste your Neon connection string as shown in the Neon console (`postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require`); the app switches it to the Psycopg 3 driver automatically. Pooled (`-pooler`) hosts are supported. URL-encode special characters in the password (`@` → `%40`).
   - `JWT_SECRET_KEY` (e.g. `python -c "import secrets; print(secrets.token_urlsafe(48))"`)

   `frontend/.env` only holds the public `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000/api/v1`).
3. `docker compose up --build`
4. Open **http://localhost:3000** (UI) · **http://localhost:8000/docs** (Swagger) · http://localhost:8000/health

The backend container applies migrations (`alembic upgrade head`) on start (`RUN_MIGRATIONS_ON_START=true` in `backend/.env`). For multiple replicas set it to `false` and run `docker compose run --rm backend alembic upgrade head` as a release step.

## Local development (without Docker)
```bash
# backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                        # then edit DATABASE_URL and JWT_SECRET_KEY (backend/.env is git-ignored)
alembic upgrade head
uvicorn app.main:app --reload               # http://localhost:8000

# frontend
cd frontend && cp .env.example .env && npm install
npm run dev                                 # http://localhost:3000
```

## Tests
```bash
cd backend && pip install -r requirements-dev.txt && pytest      # 96 tests, isolated in-memory DB
# Optional: run the same suite on PostgreSQL (use a DISPOSABLE db whose name contains "test"; tables are dropped between tests)
TEST_DATABASE_URL=postgresql+psycopg://USER:PASS@HOST/mydb_test pytest
cd frontend && npm run lint && npm run typecheck && npm run build
```
Coverage: auth & JWT (invalid/expired/forged/`alg=none`), every PBAC branch (unit + API), project/task CRUD, membership rules, completion rule, search/filter/pagination, dashboard scoping, mass-assignment, safe error responses, CORS, settings validation.

## Smoke test (run against any running instance, e.g. your Neon-backed one)
```bash
cd backend && python scripts/smoke_test.py http://localhost:8000
```
Walks through 43 checks: register/login, project + members, task create/assign/status changes/completion rule, PBAC denials, search/filter/pagination, dashboard, member removal and project deletion. It prints PASS/FAIL per step and creates throw-away `@example.com` users.

## Environment variables
See `backend/.env.example`, `frontend/.env.example` and `docs/env.md`. Backend (`backend/.env`): `APP_ENV, APP_NAME, API_V1_PREFIX, DATABASE_URL, JWT_SECRET_KEY, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, CORS_ORIGINS, LOG_LEVEL, RUN_MIGRATIONS_ON_START`. Frontend (`frontend/.env`): `NEXT_PUBLIC_API_BASE_URL` (public, build-time; rebuild the image after changing it). The backend refuses to start with missing/invalid configuration.

## Architecture
Browser → Next.js UI → (HTTPS, Bearer JWT) → FastAPI routes → services → **policy engine** `authorize(user, action, resource)` → repositories (SQLAlchemy) → Neon PostgreSQL. Routes contain no SQL or permission logic; repositories make no authorization decisions. Details: `docs/architecture.md`.

## Data model
`users` · `projects` (owner_id) · `project_members` (unique `(project_id, user_id)`) · `tasks` (project_id, creator_id, nullable assignee_id; CHECK constraints on status/priority/title). UUID keys, UTC timestamps, indexed FKs and filter columns, FK `RESTRICT` on users. Project deletion is an explicit transactional hard delete of tasks → memberships → project. Details: `docs/database.md`; migration: `backend/alembic/versions/0001_initial_schema.py`.

## API summary (`/api/v1`)
| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Projects | `POST/GET /projects`, `GET/PUT/DELETE /projects/{id}`, `POST /projects/{id}/members`, `DELETE /projects/{id}/members/{user_id}` |
| Tasks | `POST/GET /projects/{id}/tasks` (`q,status,priority,page,page_size`), `GET/PUT/DELETE /tasks/{id}` |
| Dashboard | `GET /dashboard/summary` |
| Ops | `GET /health` |

Full contract: Swagger at `/docs`, `docs/openapi.json`, `docs/api.md`.

## PBAC rules (enforced in `backend/app/policies/policy.py`)
| Action | Allowed when |
|---|---|
| View project / create task / view task | user is project owner or member |
| Update / delete project, add / remove member | user is project owner |
| Update task | creator or current assignee **and** has project access |
| Delete task | project owner **and** status is `Todo` |
| Complete task | authorized updater **and** has assignee (current member), non-empty title, valid project (else `422`) |

Denials → `403`; missing resources → `404`; unauthenticated → `401`; duplicates → `409`; validation → `422`. Full table: `docs/rules.md`.

## Assumptions & trade-offs
- Owner is an implicit member (no membership row). Owner has **no implicit right to edit tasks** they didn't create/aren't assigned — the PBAC table is followed literally (`docs/rules.md` §11).
- Removing a member keeps their task assignments but revokes their access; such a task cannot be completed until reassigned.
- "Active projects" = visible projects (no project status field exists).
- JWT is stored in `localStorage` and logout does not revoke the stateless token (documented limitation; use an HttpOnly-cookie/BFF approach for production). Tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES`.
- Members are added by e-mail in the UI (the API also accepts `user_id`).
- Tests default to in-memory SQLite for isolation/speed; the same suite can run on PostgreSQL via `TEST_DATABASE_URL` (a guard refuses databases whose name does not contain "test").
- Not implemented (out of scope / bonus): drag-and-drop board, configurable policies, Redis, WebSockets, rate limiting, refresh tokens.

## Verification status
Verified in the authoring environment: all 96 backend tests on **both SQLite and a real PostgreSQL 16**; Alembic upgrade/downgrade/drift check on **both**; the container entrypoint flow (migrate → serve → `/health`) on PostgreSQL in `production` mode; fail-fast config validation; frontend lint, typecheck, production build and a clean `npm ci` install; and a live smoke test (register → login → project → task → dashboard, CORS, frontend pages).
**Not verified here:** `docker compose up --build` itself (no Docker daemon in the authoring sandbox), connectivity to *your* Neon database, and the UI in a real browser (no browser automation was available; UI correctness is covered by typecheck/build and the API tests). Please run `docker compose up --build` once with your Neon credentials and click through register → project → task before submitting.
