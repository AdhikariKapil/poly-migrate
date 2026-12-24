# poly-migrate — Project State

## Current Phase
- **Phase 1: Foundation & Docker Scaffold**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-006).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging` (required by `kombu` Redis transport).
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- Merged `feat/scaffold-docker` (`.gitignore`, `.env.example`, `compose.yaml`, `compose.override.yaml`, `uv`, Django project) into `main`.
- Merged `feat/backend-docker-config` (`backend/Dockerfile`, `settings.py`, `celery.py`, `__init__.py`, `packaging` dep) — all 5 services (`postgres`, `mongodb`, `redis`, `backend`, `celery-worker`) verified healthy in `lazydocker`.

## In Progress
- Branch `feat/frontend-scaffold`: scaffolding `frontend/` with Vite (`react-ts`) and `@xyflow/react`.

## Next
1. Add `frontend/Dockerfile` and wire the `frontend` service into `compose.yaml` so `docker compose up --build` runs the entire stack.
2. Define the v1 **Declarative Mapping Spec JSON schema** (Pydantic model in `backend/mapping/` + TypeScript types in `frontend/`).
3. Write a seed script to load dirty MongoDB test documents for development and benchmarking.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/frontend-scaffold`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`
- **PRs:** Merged initial backend & Docker scaffold PRs
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`

## Open Questions
- None currently blocking Phase 1.
