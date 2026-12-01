# Product Requirements Document (PRD)
## Project Management Platform

**Status:** Implementation baseline  
**Product type:** Web-based project and task management application  
**Primary users:** Authenticated users who create projects, collaborate as project members, and manage tasks.

## 1. Product summary
Build a Jira/Trello-inspired platform that lets users create and manage projects, invite or remove project members, create and assign tasks, track task status and priority, and view high-level project/task statistics. The application consists of a Next.js frontend, FastAPI backend, and Neon-hosted PostgreSQL database.

The assignment places particular emphasis on authentication, centralized Policy-Based Access Control (PBAC), project/task CRUD, automated tests, Docker-based startup, and clear submission documentation.

## 2. Goals
- Provide secure registration, login, and access to protected application features.
- Let project owners create, update, and delete their projects and manage membership.
- Let project members view projects and create tasks.
- Let task creators and assignees update tasks subject to the defined policies.
- Enforce authorization centrally in the backend rather than relying on UI visibility.
- Provide a usable dashboard and responsive project/task workflows.
- Make the application reproducible through Docker Compose and document how to run and evaluate it.

## 3. Non-goals
The initial assignment scope does not require:
- Billing, subscriptions, organization/tenant administration, or public project sharing.
- Real-time collaboration, WebSockets, Redis, notifications, or email delivery.
- File attachments, comments, activity feeds, custom workflows, or custom fields.
- Native mobile applications.
- Advanced analytics beyond the listed dashboard counts.
- Configurable policy authoring UI. JSON/YAML-configurable policies are a bonus only.
- Production cloud deployment to a named hosting provider. Deployment readiness and containerized local startup are required.

## 4. Users and access model
### 4.1 User
A registered person with a unique email address and securely stored password hash. A user may own multiple projects and be a member of other projects.

### 4.2 Project owner
The user identified by `projects.owner_id`. The owner is implicitly a project member for authorization purposes. The owner can update/delete the project and can delete eligible Todo tasks under the task deletion rule.

### 4.3 Project member
A user represented in `project_members` for a project. Members can view that project and create tasks within it. Membership does not automatically grant permission to update or delete every task.

### 4.4 Task creator and assignee
The creator is the authenticated user who created the task. The assignee is an optional user assigned to work on it. Either may update a task, subject to validation and project membership constraints.

## 5. Functional requirements
### 5.1 Authentication
- Register a user with name, email, and password.
- Reject duplicate email addresses.
- Hash passwords; never store plaintext passwords.
- Authenticate credentials and issue a signed JWT access token.
- Validate JWTs on protected API requests.
- Provide a logout interaction that clears the client-held session/token. Since the baseline does not specify refresh tokens or server-side token revocation, logout does not invalidate an already-issued stateless token before its expiry.
- Protect application routes and backend endpoints.

### 5.2 Projects
- Create a project with a name and optional description.
- List projects visible to the authenticated user.
- View project details and its members.
- Update project details only as the owner.
- Delete a project only as the owner.
- Add and remove project members through dedicated endpoints.
- Prevent duplicate membership rows.
- Do not permit an unrelated user to discover or view a private project through project endpoints.

### 5.3 Tasks
- Create a task inside a project.
- View tasks only when the user has access to the parent project.
- Update a task only when the user is its creator or assignee, and all relevant task-level and project-level checks pass.
- Delete a task only when its status is `Todo` and the requester is the project owner.
- Assign a task to a valid user who belongs to the same project.
- Support search, status filtering, priority filtering, and pagination.
- Support status values `Todo`, `In Progress`, and `Completed`.
- Support priority values `Low`, `Medium`, and `High`.
- Store optional due date and created/updated timestamps.

### 5.4 Task completion
A task can be marked `Completed` only if it has an assignee and all required information is complete. For the baseline, required information means at minimum a non-empty title and a valid parent project; description and due date remain optional unless the product owner explicitly changes this rule. The backend must validate this rule even if the frontend disables or hides the completion action.

### 5.5 Dashboard
Display counts for:
- Total projects visible to the user.
- Active projects.
- Total tasks accessible to the user.
- Completed tasks.
- Pending tasks (tasks not in `Completed` status).

**Assumption:** A project is “active” when it has not been deleted; no project status field is defined in the supplied roadmap. Therefore, until a project lifecycle field is added, active projects equals the number of visible projects. The UI and API documentation must make this definition explicit rather than imply a richer lifecycle.

## 6. Non-functional requirements
- **Security:** password hashing, signed JWT validation, server-side authorization, input validation, safe error responses, and secret management through environment variables.
- **Reliability:** database constraints and automated tests for critical access rules.
- **Maintainability:** modular backend layers for API, core, models, schemas, services, repositories, and policies.
- **Usability:** responsive pages, clear validation feedback, loading states, empty states, and actionable errors.
- **Performance:** indexed foreign keys and commonly filtered columns; paginated task listings; avoid unbounded list responses.
- **Portability:** Dockerfiles for frontend/backend and Docker Compose startup.
- **Observability:** structured application logs sufficient to diagnose failed requests; do not log passwords, tokens, or secrets.

## 7. UX scope and pages
1. Registration
2. Login
3. Dashboard
4. Project listing and project creation
5. Project details, including members and project information
6. Task details, including assignee, status, priority, and due date

The task list and task creation/update interactions may be presented within project details. The roadmap does not mandate a separate task board or drag-and-drop interface.

## 8. Acceptance criteria
- A new user can register and log in; duplicate email registration is rejected.
- Unauthenticated requests to protected endpoints are rejected.
- A project member can view their project and create a task.
- A non-member cannot view a project or create a task in it.
- Only the project owner can update or delete the project.
- Only a task creator or assignee can update a task, subject to completion rules.
- Only the project owner can delete a task, and only while it is `Todo`.
- A task without an assignee cannot be completed.
- Task listing supports search, status/priority filters, and pagination.
- Dashboard counts reflect the authenticated user's accessible data.
- Automated tests cover authentication, CRUD, and the critical PBAC cases.
- `docker compose up --build` starts the frontend and backend containers with Neon configured as the database.
- README and the twelve documentation files explain setup, architecture, policies, API, data model, testing, and deployment.

## 9. Assumptions and decisions
- Email is the unique login identifier.
- The project owner is treated as a member even if no explicit `project_members` row exists.
- Only project members may be assigned tasks; an assignee must belong to the task's project.
- Task creator identity is immutable after creation.
- A task's parent project cannot be changed through ordinary task update.
- Deleting a project removes its tasks and membership records through explicit transactional cascade behavior; this must be documented and tested. If retaining historical records is later required, replace hard deletion with archival.
- The baseline uses access-token JWT authentication; refresh tokens and token revocation are outside the supplied scope.
- No roles such as Admin/Editor/Viewer are introduced; permissions are resource- and action-based.

## 10. Risks
- Ambiguous task completion wording can cause inconsistent validation. Use the explicit minimum rule above and test it.
- PBAC checks can be bypassed if implemented only in the frontend. All checks must run in backend services/policies.
- Project membership and assignment rules can drift unless enforced consistently in service logic and database relationships.
- The assignment's two-day schedule is aggressive; complete mandatory backend authorization and CRUD before optional UI polish or bonus infrastructure.
