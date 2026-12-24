# poly-migrate — Project State

## Current Phase
- **Phase 3: Django/DRF Control Plane API**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-007).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging`.
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- **Phase 1 Complete:** All 6 Docker services running and healthy; merged to `main`.
- **Phase 2 Complete:**
  - `feat/mapping-spec` (`backend/mapping/schema.py` + `backend/mapping/planner.py`)
  - `feat/connector-base` (`BaseSource/TargetConnector`, `MongoSourceConnector`, `PostgresTargetConnector`)
  - `feat/seed-mongo` (1.1M docs seeded in 52.08s via `bulk_write`)
  - `feat/file-connectors` (`JsonSourceConnector`, `CsvSourceConnector`)
  - `feat/migration-runner` (verified **1,100,000 rows migrated MongoDB → PostgreSQL in 63.65s**, `~20.2k rows/s` on `users`, `~17.0k rows/s` on `orders`, 0 skipped, live structured logs + JSON report).

## In Progress
- Merging `feat/migration-runner` and starting `feat/api-models` (`backend/api/models.py`).

## Next
1. Add `SavedMappingSpec` and `MigrationJob` models in `backend/api/models.py` + register in Django Admin.
2. Add DRF serializers, views, and Celery task (`backend/api/tasks.py`) for:
   - Live MongoDB URL connect + JSON/JSONL/CSV file upload
   - Schema inference
   - Dynamic MongoDB seeding trigger
   - Async migration execution with live status/report polling
3. Build the **React Flow graphical column-mapping dashboard** (`frontend/`).

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/migration-runner` → `feat/api-models`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`, `feat/frontend-docker`, `feat/mapping-spec`, `feat/connector-base`, `feat/seed-mongo`, `feat/file-connectors`
- **PRs:** All Phase 1 & Phase 2 PRs merged (closing `feat/migration-runner`)
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- Approval for `uv add psutil` later when adding CPU/RAM benchmark telemetry to migration runs.
