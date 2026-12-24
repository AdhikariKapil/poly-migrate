# poly-migrate — Project State

## Current Phase
- **Phase 2: Core Data Contract & Connectors**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-007).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging`.
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- **Phase 1 Complete:** All 6 Docker services running and healthy; merged to `main`.
- Merged `feat/mapping-spec` (`backend/mapping/schema.py` + `backend/mapping/planner.py`).
- Merged `feat/connector-base` (`backend/connectors/base.py`, `backend/connectors/mongo/source.py`, `backend/connectors/postgres/target.py`).
- Dynamic bulk `backend/scripts/seed_mongo.py` written (supports `--users`, `--orders`, `--batch-size`, `bulk_write`, and timing).

## In Progress
- Branch `feat/seed-mongo` / preparing to add JSON/CSV source adapters and the migration execution engine.

## Next
1. Build **`backend/connectors/files/source.py`** (`JsonSourceConnector` and `CsvSourceConnector` implementing `BaseSourceConnector`).
2. Build **`backend/migrations_engine/runner.py`** (consumes `MigrationSpec`, extracts nested objects/arrays, loads tables in topological order, idempotent upsert).
3. Expose DRF Control Plane API (`backend/api/`) for:
   - Source connection/upload (MongoDB URL, JSON/JSONL, CSV)
   - Dynamic seeding trigger (via Celery)
   - Schema inference & saving/validating specs
   - Running migrations via Celery with timing/telemetry
4. Build the **React Flow graphical column-mapping dashboard** (`frontend/`).

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/seed-mongo`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`, `feat/frontend-docker`, `feat/mapping-spec`, `feat/connector-base`
- **PRs:** All Phase 1 & Phase 2 connector PRs merged
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- Approval for `uv add psutil` later when adding CPU/RAM benchmark telemetry to migration runs.
