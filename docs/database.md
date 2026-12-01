# Database Design
## Project Management Platform

## 1. Database choice
Use Neon PostgreSQL as the cloud-hosted relational database. SQLAlchemy provides ORM/persistence access, Psycopg provides the PostgreSQL driver, and Alembic manages schema migrations.

## 2. Design principles
- Use UUID primary keys.
- Use foreign keys to preserve relationships.
- Use unique constraints to prevent duplicate identities and memberships.
- Store timestamps in UTC.
- Keep authorization context explicit in ownership, membership, creator, and assignee relationships.
- Add indexes for joins, filtering, and common lookups.
- Make deletion behavior deliberate and test it.

## 3. Tables
### 3.1 `users`
| Column | Type (recommended) | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `name` | VARCHAR(150) | Not null |
| `email` | VARCHAR(255) | Not null, unique, normalized |
| `password_hash` | TEXT | Not null |
| `created_at` | TIMESTAMPTZ | Not null |
| `updated_at` | TIMESTAMPTZ | Not null |

Do not return `password_hash` from API responses.

### 3.2 `projects`
| Column | Type (recommended) | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `name` | VARCHAR(200) | Not null |
| `description` | TEXT | Nullable |
| `owner_id` | UUID | FK to `users.id`, not null |
| `created_at` | TIMESTAMPTZ | Not null |
| `updated_at` | TIMESTAMPTZ | Not null |

### 3.3 `project_members`
| Column | Type (recommended) | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `project_id` | UUID | FK to `projects.id`, not null |
| `user_id` | UUID | FK to `users.id`, not null |
| `created_at` | TIMESTAMPTZ | Not null |

Add a unique constraint on `(project_id, user_id)`. The project owner is implicitly a member for authorization and need not have a duplicate row. If an explicit owner membership row is used instead, apply the same rule consistently.

### 3.4 `tasks`
| Column | Type (recommended) | Rules |
|---|---|---|
| `id` | UUID | Primary key |
| `project_id` | UUID | FK to `projects.id`, not null |
| `title` | VARCHAR(250) | Not null |
| `description` | TEXT | Nullable |
| `creator_id` | UUID | FK to `users.id`, not null |
| `assignee_id` | UUID | FK to `users.id`, nullable |
| `status` | VARCHAR/enum | Not null; default `Todo` |
| `priority` | VARCHAR/enum | Not null; default `Medium` |
| `due_date` | DATE | Nullable |
| `created_at` | TIMESTAMPTZ | Not null |
| `updated_at` | TIMESTAMPTZ | Not null |

The database foreign key on `assignee_id` guarantees the user exists; service validation must additionally guarantee that the assignee belongs to the task's project.

## 4. Relationships
- `users` 1-to-many `projects` through `projects.owner_id`.
- `users` many-to-many `projects` through `project_members`.
- `projects` 1-to-many `tasks`.
- `users` 1-to-many `tasks` through `tasks.creator_id`.
- `users` 1-to-many `tasks` through nullable `tasks.assignee_id`.

## 5. Indexes
Recommended:
- Unique index on normalized `users.email`.
- Unique constraint/index on `project_members(project_id, user_id)`.
- Index on `projects.owner_id`.
- Index on `project_members.user_id`.
- Index on `tasks.project_id`.
- Index on `tasks.assignee_id`.
- Index on `tasks.creator_id`.
- Composite indexes on `(project_id, status)` and `(project_id, priority)`.
- Consider `(project_id, created_at)` for stable task listing.

Use query plans and actual workload before adding more indexes.

## 6. Constraints and integrity
- Email is unique after normalization (for example, lowercase trim before persistence).
- Membership pair is unique.
- Task status and priority are constrained to the documented values, either with PostgreSQL enums or check constraints.
- Task title is non-empty after trimming.
- Project owner and task creator cannot be changed by ordinary update operations.
- Assignee must be a project member; enforce in service logic or with a more advanced database design if required.
- `updated_at` must be refreshed on update.

## 7. Delete behavior
Baseline project deletion is a hard delete by the owner. Delete dependent tasks and membership records transactionally. User deletion behavior is not specified; do not implement account deletion without defining what happens to owned projects and task history.

For users referenced as task creator/assignee, prefer `RESTRICT` or an explicit account-deactivation/anonymization strategy rather than accidental cascade deletion. The selected foreign-key behavior must be reflected in migrations and tests.

## 8. Query scope
Every project/task query must be scoped by the authenticated user's access. Do not fetch an arbitrary task by ID and return it before checking access to its parent project. Search/filter/pagination must run within the accessible project scope to avoid leaking counts or task existence.

## 9. Migrations
- Create an initial Alembic migration for all four tables and constraints.
- Commit each schema change as a new migration.
- Review generated migrations before applying.
- Use a controlled migration step before application rollout.
- Never rely on automatic table creation in a production deployment.

## 10. Assumptions
The roadmap does not specify SQL types, ID format, soft deletion, or exact cascade settings. The recommendations above are implementation assumptions chosen for a straightforward relational design. If the assignment PDF specifies a different schema, the assignment's explicit requirement takes precedence.
