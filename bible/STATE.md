# poly-migrate — Project State

## Current Phase
- **Phase 2: Core Data Contract & Connectors**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-006).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging`.
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- **Phase 1 Complete:** All 6 Docker services (`postgres`, `mongodb`, `redis`, `backend`, `celery-worker`, `frontend`) running and healthy; merged to `main`.

## In Progress
- Branch `feat/mapping-spec`: creating `backend/mapping/schema.py` (v1 Declarative Mapping Spec with Pydantic).

## Next
1. Add `backend/mapping/planner.py` (topological sorter for parent→child table load order with cycle detection).
2. Define `BaseSourceConnector` and `BaseTargetConnector` ABCs in `backend/connectors/base.py`.
3. Implement `MongoSourceConnector` and `PostgresTargetConnector`.
4. Write a seed script to load dirty MongoDB test documents for development and benchmarking.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/mapping-spec`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`, `feat/frontend-docker`
- **PRs:** All Phase 1 PRs merged
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- None currently blocking Phase 2.
