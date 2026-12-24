# poly-migrate — Project State

## Current Phase
- **Phase 1: Foundation & Docker Scaffold (Closing out)**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-006).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging` (required by `kombu` Redis transport).
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- Merged `feat/scaffold-docker`, `feat/backend-docker-config`, and `feat/frontend-scaffold` into `main`.

## In Progress
- Branch `feat/frontend-docker`: adding `frontend/Dockerfile` and wiring `frontend` into `compose.yaml` + `compose.override.yaml`.

## Next
1. Start **Phase 2: Core Data Contract & Connectors**:
   - Design the v1 **Declarative Mapping Spec JSON schema** (Pydantic model in `backend/mapping/` + TypeScript types in `frontend/`).
   - Build `BaseSourceConnector` and `BaseTargetConnector` ABCs in `backend/connectors/`.
   - Implement `MongoSourceConnector` and `PostgresTargetConnector`.
2. Write a seed script to load dirty MongoDB test documents for development and benchmarking.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/frontend-docker`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`
- **PRs:** Merged all Phase 1 scaffold PRs so far
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- None currently blocking Phase 2.
