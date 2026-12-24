# poly-migrate — Project State

## Current Phase
- **Phase 1: Foundation & Docker Scaffold**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-006).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch.
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- Created root scaffold files: `.gitignore`, `.env.example`, `compose.yaml`, `compose.override.yaml`.

## In Progress
- Running `uv init` / `uv add` in `backend/` and creating `backend/Dockerfile` + Django project skeleton.

## Next
1. Add `backend/Dockerfile` (using official `uv` image) and Django `config/` skeleton (`settings.py`, `urls.py`, `celery.py`).
2. Add `frontend/` React + TypeScript + React Flow (`@xyflow/react`) scaffold to `compose.yaml`.
3. Define the v1 **Declarative Mapping Spec JSON schema** (Pydantic model + contract doc).
4. Write a seed script to load dirty MongoDB test documents for development and benchmarking.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/scaffold-docker`
- **Commits:** Initial bible commit on `chore/init-bible`
- **PRs:** None yet
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`

## Open Questions
- None currently blocking Phase 1.
