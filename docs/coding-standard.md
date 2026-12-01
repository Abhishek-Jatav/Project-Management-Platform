# Coding Standards
## Project Management Platform

## 1. General principles
- Prefer readable, explicit code over clever abstractions.
- Apply SOLID and Clean Architecture where they reduce coupling.
- Keep modules cohesive and dependencies flowing inward toward domain/application logic.
- Avoid premature abstraction and unnecessary infrastructure.
- Do not duplicate business rules across frontend, routes, services, and policies.
- Use meaningful names and small functions with clear responsibilities.

## 2. Repository conventions
Keep `frontend/` and `backend/` at the repository root. Keep documentation and deployment files discoverable. Commit `.env.example`, never real secret files. Keep generated build artifacts and virtual environments out of version control.

## 3. Python and FastAPI
- Follow PEP 8 and use type annotations for public functions and service boundaries.
- Use consistent formatting/linting tooling where available.
- Keep route handlers thin: parse HTTP input, call a service, return a response.
- Put business rules in services and authorization decisions in `policies/`.
- Put SQLAlchemy queries in repositories or a clearly defined persistence boundary.
- Use Pydantic schemas for request and response contracts; do not expose ORM objects directly.
- Use dependency injection for database sessions and authenticated user context.
- Use explicit transaction boundaries for multi-record operations.
- Raise/translate known domain errors into stable HTTP responses.
- Avoid broad exception swallowing.
- Never log passwords, JWTs, connection strings, or other secrets.

## 4. TypeScript and Next.js
- Enable strict TypeScript settings.
- Avoid `any`; use explicit types and safe narrowing.
- Keep page components focused on composition and routing.
- Extract reusable UI and feature-specific behavior into components/hooks/modules.
- Centralize Axios configuration and API error handling.
- Use React Hook Form and Zod consistently for forms.
- Keep server/client component boundaries intentional.
- Do not place secrets in `NEXT_PUBLIC_*` variables.
- Do not rely on hidden/disabled UI controls for authorization.

## 5. Naming
- Python modules/functions/variables: `snake_case`.
- Python classes and Pydantic/SQLAlchemy models: `PascalCase`.
- TypeScript variables/functions: `camelCase`.
- React components and TypeScript types: `PascalCase`.
- Database tables/columns: consistent `snake_case`.
- Constants: uppercase with underscores where appropriate.
- API paths: plural resource names, lowercase, kebab-case only when needed.

## 6. API and schema conventions
- Use JSON request/response bodies.
- Use consistent field names and enum values across API, database, and UI.
- Validate pagination bounds and filter values.
- Return only fields required by the client.
- Document status codes and error responses.
- Never accept `owner_id` or `creator_id` from a client as authoritative; derive them from the authenticated user.
- Do not expose password hashes or internal security fields.

## 7. Database conventions
- Use UUID primary keys consistently.
- Define foreign keys and uniqueness constraints.
- Add indexes based on known access patterns.
- Use Alembic migrations for every schema change.
- Avoid destructive schema changes without a migration plan.
- Ensure ORM relationship and delete behavior matches the documented rules.
- Store timestamps consistently in UTC; serialize as ISO 8601.

## 8. Security conventions
- Hash passwords with a mature password-hashing algorithm/library.
- Use strong, environment-provided JWT signing secrets and short, documented token lifetimes.
- Validate JWT signature, expiry, and expected claims.
- Use HTTPS in deployed environments.
- Validate and normalize email addresses consistently.
- Prevent mass assignment by using explicit update schemas.
- Scope all resource queries by authorization context.
- Treat all client input as untrusted.
- Redact credentials and tokens from logs and error reports.

## 9. Testing conventions
- Name tests by behavior and expected outcome.
- Test both allowed and denied policy paths.
- Use isolated test data and a test database or controlled test schema.
- Avoid tests that depend on execution order.
- Include regression tests for every fixed authorization defect.
- Keep tests deterministic and avoid calling the production Neon database.

## 10. Git conventions
- Use small, meaningful commits.
- Suggested commit prefixes: `feat`, `fix`, `test`, `docs`, `refactor`, `chore`.
- Do not commit secrets, generated files, or unrelated formatting churn.
- Keep the default branch in a runnable state where practical.
- Include migration and documentation changes with the feature they describe.

## 11. Review checklist
- Is the change within assignment scope?
- Are types and validation explicit?
- Are business rules in the correct layer?
- Are PBAC checks enforced server-side?
- Are database constraints and transactions correct?
- Are success, error, loading, and empty states handled?
- Are tests added for critical paths?
- Are docs and API contracts still consistent?
