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
- Merged `feat/scaffold-docker` (`.gitignore`, `.env.example`, `compose.yaml`, `compose.override.yaml`, `uv`, Django project) into `main`.

## In Progress
- Branch `feat/backend-docker-config`: adding `backend/Dockerfile` and environment-driven `backend/config/settings.py`.

## Next
1. Add `backend/config/celery.py` and `backend/config/__init__.py` so the Celery worker boots cleanly.
2. Run `docker compose up --build` and verify `postgres`, `mongodb`, `redis`, `backend`, and `celery-worker` are all healthy.
3. Add `frontend/` React + TypeScript + React Flow (`@xyflow/react`) scaffold via Vite.
4. Define the v1 **Declarative Mapping Spec JSON schema** (Pydantic model + contract doc).

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/backend-docker-config`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`
- **PRs:** Merged initial scaffold PRs
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`

## Open Questions
- None currently blocking Phase 1.
