# Deployment and Runtime Guide
## Project Management Platform

## 1. Deployment target
The supplied roadmap requires Dockerfiles for frontend and backend, a Docker Compose file, and a working startup command. It does not specify a cloud application host. Neon PostgreSQL remains cloud-hosted.

## 2. Runtime components
- `frontend`: Next.js application.
- `backend`: FastAPI application served by Uvicorn.
- External managed database: Neon PostgreSQL.

No local PostgreSQL service is required in the baseline Compose topology.

## 3. Container requirements
### Frontend image
- Install dependencies from the lockfile.
- Build the Next.js application.
- Run the production server in the container.
- Expose the configured application port.
- Use a non-root runtime user where practical.
- Pass only public runtime/build configuration to the frontend.

### Backend image
- Install pinned Python dependencies.
- Run Uvicorn using the application entry point.
- Read database/JWT configuration from environment variables.
- Avoid copying local virtual environments, caches, or secrets into the image.
- Use a non-root runtime user where practical.

## 4. Docker Compose
The root `docker-compose.yml` should define frontend and backend services, build contexts, ports, environment configuration, and service dependencies where relevant.

Required startup command:
```bash
docker compose up --build
```

The command should start both containers. The backend must connect to Neon using the configured `DATABASE_URL`. Do not put real credentials in the Compose file; use environment interpolation or an untracked environment file.

## 5. Local setup procedure
1. Clone the GitHub repository.
2. Install Docker Desktop and ensure Docker Compose is available.
3. Create local environment files from `backend/.env.example` and `frontend/.env.example`.
4. Set the Neon connection string and JWT secret.
5. Confirm the database is reachable.
6. Apply Alembic migrations using the documented migration command.
7. Run `docker compose up --build`.
8. Open the frontend at its configured local URL.
9. Open FastAPI Swagger/OpenAPI documentation at the backend's documented docs path.

The exact port numbers and migration command must match the actual implementation and README.

## 6. Database migrations
Run migrations as a deliberate deployment step before serving traffic that depends on the new schema. Avoid running migrations concurrently from every application replica. Back up or otherwise protect important data before destructive schema changes.

## 7. Health and operational readiness
Recommended:
- Backend health endpoint that checks application readiness and database connectivity.
- Container health checks where practical.
- Structured logs to stdout/stderr.
- Clear startup failure if configuration is invalid.
- No secrets or personal data in logs.
- Graceful handling of database connection interruptions.

## 8. CI with GitHub Actions (bonus)
A workflow may:
1. Check out the repository.
2. Set up Python and Node.js.
3. Install backend and frontend dependencies.
4. Run Pytest.
5. Run frontend lint/type checks.
6. Build the frontend and backend image.
7. Optionally validate Docker Compose configuration.

Do not require production secrets for tests that can use an isolated test database. Do not deploy automatically unless a deployment target and approval process are defined.

## 9. Production considerations
Before a real public deployment:
- Serve over HTTPS.
- Use a secure cookie-based or otherwise reviewed token storage strategy.
- Restrict CORS.
- Set strong secrets and rotate them appropriately.
- Configure database connection pooling appropriately for Neon.
- Apply migrations through a controlled release process.
- Add rate limiting to authentication endpoints if exposed publicly.
- Review backups, monitoring, and incident response.
- Consider audit logging and soft deletion if business retention requirements emerge.

## 10. Troubleshooting
- **Database connection failure:** verify `DATABASE_URL`, SSL requirements, credentials, and network access.
- **CORS error:** confirm the browser origin is in `CORS_ORIGINS`.
- **Frontend cannot reach API:** verify `NEXT_PUBLIC_API_BASE_URL` and container/network configuration.
- **JWT rejected:** verify signing secret, algorithm, expiry, and token format.
- **Migration mismatch:** inspect Alembic revision state and apply migrations in order.

## 11. As-built commands
- Start everything: `cp backend/.env.example backend/.env` (edit `DATABASE_URL`, `JWT_SECRET_KEY`) and `cp frontend/.env.example frontend/.env`, then `docker compose up --build`.
- Frontend: http://localhost:3000 · API: http://localhost:8000 · Swagger UI: http://localhost:8000/docs · OpenAPI JSON: http://localhost:8000/api/v1/openapi.json · Health: http://localhost:8000/health.
- Migrations: by default the backend entrypoint applies `alembic upgrade head` on start (`RUN_MIGRATIONS_ON_START=true`). Manual: `docker compose run --rm backend alembic upgrade head`, or locally `cd backend && alembic upgrade head`.
- Local development without Docker: backend `cd backend && pip install -r requirements-dev.txt && uvicorn app.main:app --reload`; frontend `cd frontend && npm install && npm run dev`.
- Neon: use the **direct** (non-pooled) connection string for migrations if the pooled endpoint rejects DDL; keep `sslmode=require`.
