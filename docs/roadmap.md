# Product and Delivery Roadmap
## Project Management Platform

## 1. Product direction
Deliver a compact, secure project/task management platform inspired by Jira/Trello. The first release focuses on project ownership, membership, task assignment and status tracking, dashboard summaries, and centralized PBAC.

## 2. Release 1 — Assignment baseline
### Must-have
- Next.js + TypeScript frontend.
- FastAPI backend with modular layers.
- Neon PostgreSQL database and Alembic migrations.
- Registration, login, JWT validation, protected APIs.
- Centralized PBAC.
- Project CRUD and member management.
- Task CRUD, assignment, status/priority, search, filters, pagination.
- Dashboard counts.
- Pytest coverage of authentication and PBAC.
- Dockerfiles, Docker Compose, `.env.example`, README, and API documentation.

### Acceptance gate
All P0 acceptance criteria in `prd.md` and all mandatory scenarios in `testing.md` pass. The application starts using `docker compose up --build`.

## 3. Release 1.1 — Quality improvements
Potential improvements after baseline:
- Broader automated test coverage.
- Better empty/loading/error states and accessibility review.
- Improved dashboard visualizations using Recharts.
- Stronger session handling and token revocation if required.
- Better operational logging and health checks.
- GitHub Actions for automated tests and build validation.

## 4. Later possibilities (not assignment commitments)
Only consider these after the baseline is stable:
- Drag-and-drop task board.
- Configurable PBAC policies in JSON/YAML.
- Redis caching.
- WebSockets and real-time collaboration.
- Notifications and email.
- Activity history, comments, attachments, and audit trail.
- Project lifecycle states and richer reporting.

These are possible future directions, not requirements implied by the supplied roadmap.

## 5. Prioritization
| Priority | Scope |
|---|---|
| P0 | Authentication, PBAC, database, project/task CRUD, frontend integration, Docker and submission |
| P1 | Testing, filtering, pagination, validation, error handling |
| P2 | CI/CD, drag-and-drop, configurable PBAC, Redis, WebSockets |

Resolve security and correctness before adding convenience features.

## 6. Dependencies and critical path
1. Environment and project skeleton.
2. Database schema and migrations.
3. Authentication and current-user context.
4. Central policy engine.
5. Project APIs.
6. Task APIs.
7. Frontend pages and integration.
8. Automated verification.
9. Docker packaging and documentation.

PBAC depends on reliable identity and persisted project/task relationships. Frontend integration depends on stable API schemas. Docker verification depends on correct environment configuration.

## 7. Risks and mitigations
| Risk | Mitigation |
|---|---|
| PBAC implemented inconsistently | Centralize policy decisions and test every allow/deny path |
| Two-day schedule is too aggressive | Prioritize P0; defer bonus scope |
| Ambiguous completion rule | Adopt the explicit baseline in `rules.md`; align tests and UI |
| Membership/assignee mismatch | Validate assignee membership in service layer |
| Data leakage through search/counts | Scope queries before filtering and aggregation |
| Secrets committed accidentally | Use `.env.example`, ignore local env files, review commits |
| Documentation/API drift | Treat this document set as one contract and update together |

## 8. Delivery checklist
- [ ] GitHub repository (to be created/pushed by the submitter)
- [x] Complete source code
- [x] README.md
- [x] Swagger/OpenAPI documentation or Postman collection
- [x] Frontend and backend Dockerfiles
- [x] `docker-compose.yml`
- [x] `.env.example`
- [x] Alembic migration files
- [x] Automated tests
- [ ] Meaningful Git commit history (to be created by the submitter)
- [x] All twelve project documentation files
- [ ] Verified `docker compose up --build` (requires Docker and your Neon credentials; not run in the authoring sandbox)

## 9. Definition of done
The baseline is complete when a user can register, log in, create a project, manage membership, create and assign tasks, track task status/priority, search and filter tasks, and see scoped dashboard counts; when all access rules are enforced by the backend and covered by tests; and when another developer can configure Neon and run the application from the repository instructions.
