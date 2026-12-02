# ARTH Project Management Platform

ARTH lets registered users organize projects, manage membership, assign and track tasks, and see dashboard totals for the projects they belong to.

## Architecture

| Layer | Implementation |
| --- | --- |
| Client | React, React Router, Tailwind CSS, Vite, and Axios. The auth context restores the browser session with `/api/auth/me`. Protected routes redirect signed-out users to sign in. |
| HTTP API | FastAPI routers validate input with Pydantic schemas and call services. Centralized exception handling produces JSON error envelopes. Request logs record the method, route template, and outcome. |
| Services | Services coordinate authorization, database operations, and transaction commits. FastAPI provides a SQLAlchemy session per request. |
| Authorization | The dedicated `backend/app/authorization/` package evaluates policy decisions through `authorize(user, action, resource)`. |
| Persistence | PostgreSQL enforces relational constraints. SQLAlchemy declares models, and Alembic owns schema changes. |
| Deployment | Docker Compose starts PostgreSQL, then the API, then Nginx. Nginx serves the built SPA and proxies same-origin `/api/` requests to FastAPI. |

## Database schema

| Table | Data and constraints |
| --- | --- |
| `users` | Integer ID, name, unique normalized email, Argon2id password hash, and creation/update timestamps. |
| `projects` | Integer ID, name, optional description, owner foreign key to `users`, and timestamps. The owner key is indexed. |
| `project_members` | Integer ID, project and user foreign keys, and join timestamp. The project/user pair is unique. The reverse lookup by user is indexed. |
| `tasks` | Integer ID, project, creator, optional assignee, title, optional description and due date, status, priority, and timestamps. Project, creator, assignee, status, and priority are indexed. Database checks constrain status to `Todo`, `In Progress`, or `Completed` and priority to `Low`, `Medium`, or `High`. |
| `revoked_tokens` | JWT ID as primary key and indexed expiration time in Unix seconds. This supports logout across backend processes. |

The project and its owner membership are inserted in the same transaction. Deleting a project cascades to its tasks and memberships. The nullable task assignee foreign key uses `ON DELETE SET NULL`. The owner and creator foreign keys preserve accountability for existing records.

## Policy-based access control

Authentication establishes the actor from a signed, expiring JWT. Authorization uses resource relationships and attributes exclusively. RBAC roles and role-based grants are prohibited. The API uses the centralized policy result even when the client hides an unavailable control.

| Policy | Allow condition |
| --- | --- |
| Project visibility | The caller belongs to the project. The same membership scope applies to project lists, task lists, and dashboard statistics. |
| Project update | The caller owns the project. |
| Project deletion | The caller owns the project. |
| Task creation | The caller belongs to the target project. |
| Task update | The caller belongs to the project and is the persisted task creator or current assignee. The check precedes any changes to the task. |
| Task deletion | The caller can see the project, owns it, and the current task status is `Todo`. |
| Task completion | The proposed task has an existing assignee and a nonblank title and description. The service applies this check when creating a completed task or saving any update whose result is completed, in addition to the creation or update policy. |

Members can read a project roster. Only the project owner can add or remove members. Removing the owner returns a conflict. The policy engine denies unknown actions, mismatched resource types, and missing policy context. Failed authentication produces `401`. Policy denial produces `403`.

## Run with Docker

Prerequisites are Docker with Linux containers and the Compose plugin. From the repository root:

```sh
docker compose up --build
```

Open [the application](http://localhost:8080) and register an account. The default host binding is `127.0.0.1:8080`. The backend waits for PostgreSQL to pass its health check, runs `alembic upgrade head`, and starts Uvicorn. Nginx starts after the backend readiness check succeeds.

```sh
docker compose ps
docker compose logs -f backend
docker compose down
```

`docker compose down` preserves the named PostgreSQL volume. `docker compose down --volumes` deletes the local Compose database. Copy the root `.env.example` to `.env` to override Compose settings. For deployment, supply a stable random signing key and a unique database password, configure HTTPS at the ingress, and plan backups for the database volume.

## Run locally

Use Python 3.12, Node.js 22 with npm, and a PostgreSQL instance reachable from your machine. Provision a database and a database user with permission to run the Alembic migrations. The examples assume a local PostgreSQL instance on port 5432. Substitute its credentials and URL-encode any reserved characters in the password.

From the repository root, prepare the backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:DATABASE_URL = 'postgresql+psycopg://arth:replace-me@127.0.0.1:5432/arth'
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_hex(64))"
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

On macOS or Linux, use `source .venv/bin/activate`. Set the two environment variables with `export DATABASE_URL='postgresql+psycopg://arth:replace-me@127.0.0.1:5432/arth'` and `export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(64))')"`, then run the same migration and Uvicorn commands. The backend settings read the process environment. The backend environment example lists settings to export.

In a second terminal at the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open [the Vite app](http://localhost:5173). Vite forwards `/api` to `http://127.0.0.1:8000`. For a production bundle, run `npm run build`. The built app expects the host to route `/api` to FastAPI and to serve `index.html` for client routes, as the Nginx image does.

## Environment variables

| Where | Variable | Behavior |
| --- | --- | --- |
| Backend | `DATABASE_URL` | PostgreSQL connection URL for the app and Alembic. Compose startup builds it from the `POSTGRES_*` settings. |
| Backend / Compose | `SECRET_KEY` | JWT signing secret. Use random values of at least 32 bytes for HS256, 48 for HS384, or 64 for HS512. With an empty Compose value, each backend start generates a fresh key and existing sessions expire on restart. |
| Backend / Compose | `JWT_ALGORITHM` | `HS256` by default. Also accepts `HS384` and `HS512`. |
| Backend / Compose | `ACCESS_TOKEN_EXPIRE_MINUTES` | Defaults to `30`. Valid range is 1–1440 minutes. |
| Compose | `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Defaults are `arth`, `arth`, and `arth-local-development`. PostgreSQL applies initialization values when creating a fresh volume. Changing `.env` alone does not rotate credentials on an existing volume. |
| Backend container | `POSTGRES_HOST` | Host used to construct the database URL. Compose sets `db` on its private network. |
| Compose | `FRONTEND_BIND_ADDRESS`, `FRONTEND_PORT` | Defaults are `127.0.0.1` and `8080`. These control the Nginx host binding. |
| Frontend | `VITE_API_BASE_URL` | Public URL prefix built into the client. Defaults to `/api`. The Docker build uses `/api`. |
| Frontend | `API_PROXY_TARGET` | Vite local proxy target. Defaults to `http://127.0.0.1:8000`. |
| Backend template | `ENVIRONMENT`, `CORS_ALLOWED_ORIGINS` | Reserved template values. The shipped proxy configurations use a same-origin API. |

## API documentation

Use [Swagger UI](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) when running Uvicorn directly. In Compose, send requests to the same host and port as the frontend, using the endpoint paths below. Supply `Authorization: Bearer <access_token>` for protected endpoints. Registration and login are public.

| Method | Path | Request and outcome |
| --- | --- | --- |
| POST | `/api/auth/register` | `name`, `email`, `password` → user profile, `201`. Passwords must contain 12–128 characters. |
| POST | `/api/auth/login` | `email`, `password` → `access_token`, `token_type`, and `expires_in` in seconds. |
| GET | `/api/auth/me` | Current user profile. |
| POST | `/api/auth/logout` | Revokes the presented bearer token and returns confirmation. |
| GET / POST | `/api/projects` | List accessible projects, or create a project with `name` and optional `description` (`201`). |
| GET / PUT / DELETE | `/api/projects/{project_id}` | Read, replace project details, or delete. PUT takes `name` and optional `description`. |
| GET / POST | `/api/projects/{project_id}/members` | List project members, or add a registered `user_id` (`201`). |
| DELETE | `/api/projects/{project_id}/members/{user_id}` | Remove the specified project membership. |
| GET / POST | `/api/projects/{project_id}/tasks` | List tasks in the project, or create a task (`201`). |
| GET | `/api/tasks` | Search and page through tasks in accessible projects. |
| GET / PUT / PATCH / DELETE | `/api/tasks/{task_id}` | Read, replace, partially update, or delete a task. |
| GET | `/api/dashboard/stats` | Returns `total_projects`, `active_projects`, `total_tasks`, `completed_tasks`, and `pending_tasks`. |

Task creation and PUT use `title` plus optional `description`, `assignee_id`, `due_date` (ISO 8601), `status` (default `Todo`), and `priority` (default `Medium`). PUT supplies the complete editable state, so omitted fields receive their defaults or become null. PATCH updates only supplied fields. Projects and task titles are trimmed and limited to 255 characters.

Both task list endpoints accept `search`, `status`, `priority`, `page` (starts at 1), and `limit` (1–100, default 20). The global list also accepts `project_id`. Filters combine with AND. Search matches literal text in the title or description case-insensitively. Results sort by descending task ID, and `total` counts filtered, accessible tasks before pagination.

```json
{"success":true,"data":{"items":[],"total":0,"page":1,"limit":20}}
```

```json
{"success":false,"error":{"code":"forbidden","message":"Access denied."}}
```

Successful deletions return `200` and the deleted ID. Invalid or missing credentials return `401`, policy denials `403`, missing resources `404`, duplicates or protected owner removal `409`, and invalid input `422`. Validation errors can include field locations and error codes under `error.details`. The internal `GET /healthz` endpoint checks the database and returns `503` if the readiness query fails.

## Engineering assumptions and trade-offs

- A project is active when it contains at least one Todo or In Progress task. Pending tasks are tasks in those two statuses. Empty projects count toward total projects.
- New task assignees must belong to the project. Removing a member clears their assignments on open tasks and preserves completed-task history. Reopening a completed task requires a current member as assignee or an explicit unassignment if the historical assignee has left.
- User IDs identify members in the API and UI. Users can find their own ID in the signed-in sidebar.
- The browser keeps the access token in tab-scoped session storage. Logging out revokes one token, leaving other sessions active. Expired revocations are pruned on logout.
- Pagination uses offsets for straightforward page navigation. Concurrent inserts and deletes can shift results between page requests. PostgreSQL row locks serialize writes within a project to keep authorization checks and mutations consistent.
- API tests use disposable SQLite databases with foreign keys enabled. They exercise the FastAPI stack in-process through HTTPX. PostgreSQL-specific locking and deployment behavior are best checked with the Compose stack.

## Run the tests

From `backend/` with its dependencies installed:

```sh
python -m pytest -q app/tests
```

Coverage includes registration, credential validation, token rejection and revocation, project and task CRUD, membership rules, filtered pagination, dashboard scoping, and allow/deny checks for all seven policies. Tests supply their own database and signing settings.
