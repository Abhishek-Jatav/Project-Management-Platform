# System Architecture
## Project Management Platform

## 1. Architecture overview
The system uses a three-part web architecture:

- **Frontend:** Next.js, TypeScript, Tailwind CSS, Axios.
- **Backend:** FastAPI, Python, SQLAlchemy, Pydantic, JWT.
- **Database:** Neon PostgreSQL, accessed through Psycopg and SQLAlchemy.
- **Supporting tools:** Alembic, Docker, Docker Compose, Pytest, GitHub, GitHub Actions.

The browser communicates with the FastAPI REST API over HTTP(S). The API validates input, authenticates the request, invokes application services, checks centralized PBAC policies, and reads/writes PostgreSQL through repositories.

## 2. Logical architecture
```text
Browser
  |
  v
Next.js UI (pages, components, forms)
  |
  | HTTPS / JSON, JWT access token
  v
FastAPI API layer
  |-- Authentication dependencies
  |-- Pydantic request/response schemas
  v
Application services
  |-- Project service
  |-- Task service
  |-- Dashboard/query service
  |-- Central authorization policy
  v
Repository layer (SQLAlchemy)
  |
  v
Neon PostgreSQL
```

## 3. Frontend architecture
Organize the frontend by feature rather than putting all behavior in page components.

- `app/`: route pages and layouts.
- `components/`: reusable UI elements such as inputs, dialogs, tables, badges, and navigation.
- `features/auth/`: registration/login forms and session behavior.
- `features/projects/`: project list, details, member management.
- `features/tasks/`: task forms, task list, filters, and task details.
- `features/dashboard/`: summary cards and charts if used.
- `lib/`: Axios client, API error normalization, and shared utilities.
- `types/`: shared frontend TypeScript types.

Use React Hook Form for form state and Zod for client-side validation. Client validation improves usability but does not replace Pydantic/backend validation. Axios is the API transport. Keep API calls out of presentational components where practical.

## 4. Backend architecture
Use the roadmap's modular structure:

| Module | Responsibility |
|---|---|
| `api/` | HTTP routes, dependencies, status codes |
| `core/` | settings, database setup, security, shared configuration |
| `models/` | SQLAlchemy persistence models |
| `schemas/` | Pydantic request/response contracts |
| `services/` | use cases and business rules |
| `repositories/` | database queries and persistence operations |
| `policies/` | centralized PBAC authorization |
| `tests/` | unit and API/integration tests |

### Request flow
1. FastAPI receives the request.
2. Authentication dependency validates the JWT and resolves the current user.
3. Pydantic validates request data.
4. The route calls one application service.
5. The service loads the required resource and related context through repositories.
6. The service calls the central policy function before performing a protected operation.
7. The repository persists changes within a transaction.
8. The route returns a documented response schema.

Routes should not contain SQL queries or scattered authorization conditions. Services should not depend on FastAPI request objects. Repositories should not decide whether a user is allowed to perform an action.

## 5. Authorization architecture
Implement a single conceptual interface: `authorize(user, action, resource)`. The policy layer evaluates the authenticated user, requested action, and resource context. It returns an allow/deny decision; the service translates denial into HTTP 403.

Policies must cover project membership, project ownership, task creator/assignee relationships, task status, and completion prerequisites. The resource context must include the parent project when evaluating task permissions.

Never trust user-supplied owner IDs, creator IDs, or membership claims. Derive identity from the authenticated principal and persisted records.

## 6. Data architecture
Four core tables:
- `users`
- `projects`
- `project_members`
- `tasks`

Use UUID primary keys, foreign keys, uniqueness constraints, and timestamps. `project_members` represents a many-to-many relationship between users and projects. `projects.owner_id` records the owner. `tasks.project_id` identifies the parent project; `creator_id` records the creator; `assignee_id` is nullable.

Use Alembic for schema evolution. Keep migrations committed and apply them as a controlled deployment step.

## 7. Authentication and session architecture
The backend verifies credentials, hashes passwords using a mature password-hashing implementation, and signs JWT access tokens. Tokens should include a subject identifying the user and an expiry. Validate signature, expiry, and expected token claims on every protected request.

The frontend should keep tokens out of URLs and logs. For a short assignment implementation, a carefully handled token-based session may be used. For a production deployment, prefer an HttpOnly, Secure, SameSite cookie-based session or a well-reviewed BFF approach to reduce exposure to browser script access. The chosen storage and CSRF strategy must be documented. Do not claim that client logout revokes a stateless token unless a revocation mechanism is implemented.

## 8. Deployment topology
Docker Compose starts:
- `frontend` container
- `backend` container

Neon PostgreSQL remains cloud-hosted. The backend connects to Neon using a secret connection string. The frontend communicates with the backend using its configured API base URL. Local development may run either service outside Docker, but the documented baseline command is `docker compose up --build`.

GitHub Actions is a bonus CI workflow for dependency installation, tests, and build validation. No cloud deployment provider is specified.

## 9. Cross-cutting concerns
- **Validation:** Pydantic on the backend; React Hook Form/Zod on the frontend.
- **Errors:** consistent JSON error shape; avoid leaking stack traces or internal SQL details.
- **Transactions:** multi-step membership, project deletion, and task operations should be atomic.
- **Logging:** request correlation where practical; redact secrets and credentials.
- **Migrations:** Alembic migration files are source-controlled.
- **Testing:** unit tests for policies/services and API tests for authorization boundaries.

## 10. Architectural constraints
- No microservices; one modular FastAPI application is sufficient.
- No Redis, WebSockets, queues, or event bus in the baseline.
- Do not duplicate business rules in the frontend.
- Keep authorization centralized and explicit.
- Neon is the database; Docker Compose does not need to run a local PostgreSQL container for the submitted configuration.

## 11. Implementation decisions (as built)
- **Token storage:** the frontend keeps the JWT in `localStorage` and sends it as a Bearer header (Axios request interceptor). This is the short-assignment option described in section 7; it is readable by any script running on the page, so XSS would expose it. The frontend renders no raw HTML, but for a public deployment move to an HttpOnly/Secure/SameSite cookie or a BFF. CSRF is not applicable to the Bearer-header design; CORS allows only the configured origins and `allow_credentials=false`.
- **Session expiry:** a `401` on any protected call clears the token and redirects to `/login?expired=1`. Logout clears the client token only; the stateless JWT remains valid until it expires (default 30 minutes).
- **Policy engine:** `backend/app/policies/policy.py` is pure (no DB/HTTP). Services build `ProjectResource`/`TaskResource` contexts from persisted rows, call `authorize()`/`require()`, and never trust client-supplied owner/creator IDs.
- **Frontend auth guard:** the `(app)` route group wraps all authenticated pages in `AuthGuard`. This is a usability layer only; every endpoint enforces authentication and PBAC server-side.
