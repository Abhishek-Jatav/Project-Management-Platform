# Environment Configuration
## Project Management Platform

## 1. Principles
- Keep secrets outside source control.
- Commit `.env.example` with placeholder values only.
- Validate required settings at backend startup.
- Never expose database credentials or JWT signing secrets to the browser.
- Use separate credentials for local/test/production environments.

## 2. Backend environment variables
| Variable | Required | Description |
|---|---|---|
| `APP_ENV` | Yes | `development`, `test`, or `production` |
| `APP_NAME` | No | Application display/name setting |
| `API_V1_PREFIX` | No | API prefix; recommended `/api/v1` |
| `DATABASE_URL` | Yes | Neon PostgreSQL connection string |
| `JWT_SECRET_KEY` | Yes | Strong signing secret |
| `JWT_ALGORITHM` | Yes | Approved JWT signing algorithm, e.g. `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Yes | Access-token lifetime |
| `CORS_ORIGINS` | Yes | Allowed frontend origins |
| `LOG_LEVEL` | No | Application log verbosity |

Use the exact connection-string format required by the installed Psycopg/SQLAlchemy configuration. Neon may provide pooled and direct connection strings; select the appropriate one for the runtime and migration workflow.

## 3. Frontend environment variables
| Variable | Required | Description |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | Yes | Public API origin/base path used by browser requests |

Only values intended to be public may use the `NEXT_PUBLIC_` prefix. Do not put `DATABASE_URL`, `JWT_SECRET_KEY`, or private service credentials in frontend variables.

## 4. Example env files (as built: two separate files)
The project ships `backend/.env.example` (copy to `backend/.env`) and `frontend/.env.example` (copy to `frontend/.env`). The combined listing below shows both:
```dotenv
APP_ENV=development
APP_NAME=Project Management Platform
API_V1_PREFIX=/api/v1
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require
JWT_SECRET_KEY=replace-with-a-long-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
CORS_ORIGINS=http://localhost:3000
LOG_LEVEL=INFO

NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

This is a template only. Replace placeholders with actual values in a local, untracked environment file.

## 5. Secret handling
- Generate a cryptographically random JWT secret.
- Do not reuse production secrets in development or tests.
- Restrict access to Neon credentials.
- Rotate credentials if they are exposed.
- Do not paste secrets into issue trackers, logs, screenshots, or documentation.
- Ensure Docker Compose passes variables to the backend without baking secrets into images.

## 6. Environment validation
The backend should fail fast with a clear startup error if required configuration is missing or malformed. Validate CORS origins and token lifetime. Keep test configuration isolated and point tests to a dedicated test database/schema.

## 7. Neon connectivity
Neon is cloud-hosted; Docker Compose runs the frontend and backend only. Ensure the database connection uses TLS/SSL as required by Neon. Verify connectivity from the backend container and ensure network egress is available in the execution environment.

## 8. Frontend/backend origin configuration
The browser loads the Next.js app and sends API requests to `NEXT_PUBLIC_API_BASE_URL`. Configure FastAPI CORS to allow the exact frontend origin(s). Avoid wildcard origins when credentials/cookies are used.

## 9. Additional runtime variable (as built)
| Variable | Required | Description |
|---|---|---|
| `RUN_MIGRATIONS_ON_START` | No (default `true`) | When `true`, the backend container runs `alembic upgrade head` before starting Uvicorn. Set `false` for multi-replica deployments and run migrations as a separate release step. |

Startup validation (implemented in `backend/app/core/config.py`): `APP_ENV` must be `development|test|production`; `JWT_SECRET_KEY` ≥ 16 chars; `JWT_ALGORITHM` ∈ HS256/384/512; `ACCESS_TOKEN_EXPIRE_MINUTES` 1–1440; `CORS_ORIGINS` explicit http(s) origins, no wildcard.
`NEXT_PUBLIC_API_BASE_URL` is baked into the frontend bundle **at build time** (Next.js reads `frontend/.env` while building, including inside Docker); rebuild the frontend image if it changes. `RUN_MIGRATIONS_ON_START` lives in `backend/.env`.

Note (as built): `DATABASE_URL` may be given as `postgresql://…` or `postgres://…` (as Neon displays it); the settings loader rewrites the scheme to `postgresql+psycopg://`. The engine disables server-side prepared statements (`prepare_threshold=None`) so Neon's PgBouncer-pooled hosts work.
