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
- Merged `feat/mapping-spec` (`backend/mapping/schema.py` + `backend/mapping/planner.py` verified with topological order check).

## In Progress
- Branch `feat/connector-base`: creating `backend/connectors/base.py` (`BaseSourceConnector`, `BaseTargetConnector`, `SourceField`, `SourceSchema`).

## Next
1. Implement `MongoSourceConnector` in `backend/connectors/mongo/source.py`.
2. Implement `PostgresTargetConnector` in `backend/connectors/postgres/target.py`.
3. Write a seed script to load dirty MongoDB test documents for development and benchmarking.
4. Build the batch migration engine (`backend/migrations_engine/`).

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/connector-base`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`, `feat/frontend-docker`, `feat/mapping-spec`
- **PRs:** All Phase 1 & Mapping Spec PRs merged
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- None currently blocking Phase 2.
