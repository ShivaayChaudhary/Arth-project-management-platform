# Repository instructions

## Stack

- Backend uses Python, FastAPI, Pydantic, SQLAlchemy, Alembic, and PostgreSQL.
- Frontend uses React, Vite, Tailwind CSS, React Router, and Axios.
- Use Pytest for backend tests. Use Docker and Docker Compose for the backend, frontend, and PostgreSQL services.

## Authorization

- RBAC must never be used. Do not add role-based grants, role tables, role claims, role decorators, or administrative bypasses. Ownership, membership, creation, and assignment are relationships to individual resources.
- Every protected operation must go through the server-side PBAC entry point `authorize(user, action, resource)` in `backend/app/authorization/policy_engine.py`. Keep permission predicates in the authorization package. Callers supply the authenticated user, the requested action, and the authoritative resource or creation context. Deny by default for unknown actions or resource types and missing policy context.
- Apply PBAC before returning protected data or making changes. Scope lists, search, pagination totals, and dashboard aggregates to authorized resources, including tasks within visible projects. Frontend route guards and visibility controls are for user experience only.
- Project visibility requires membership. Create the owner's membership with the project in the same transaction. Only the project owner may update or delete the project or add or remove members.
- Task creation requires project membership. Only the task creator or current assignee may update a task. Evaluate update permission against the persisted task before applying changes.
- Task deletion requires both project ownership and current status of Todo.
- A transition to Completed also requires a valid assignee and all required fields, including a nonblank title and description. Evaluate completion against the proposed final state and enforce it on every update path that can mark a task Completed.

## Backend boundaries

- Keep routers thin. Use FastAPI dependencies for authentication and request-scoped database sessions, Pydantic schemas for API validation, and services for workflows and transaction boundaries. Keep SQLAlchemy models and session setup in their respective packages.
- Keep JWT authentication in reusable security dependencies. Validate signature and expiration, securely hash passwords with Argon2 or bcrypt, and never expose password hashes or secrets. Return 401 for failed authentication and 403 for authenticated authorization denials, with centralized exception handling.
- Manage schema changes through reviewed Alembic migrations. Enforce foreign keys and unique project memberships in PostgreSQL. Use environment configuration for credentials and configuration values.
- Add Pytest coverage for allowed and denied policies and for protected API flows, including cross-project access and invalid task completion.

## Frontend boundaries

- Keep page composition, layouts, reusable components, API calls, shared state, hooks, and utilities in the corresponding `frontend/src` directories.
- Use the Vite API base URL to configure HTTP requests. Treat all `VITE_*` values as public. Keep real environment files and secrets out of version control and commit placeholder-only `.env.example` files.
