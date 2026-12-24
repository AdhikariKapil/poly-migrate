# poly-migrate — Project State

## Current Phase
- **Phase 4: React Flow Graphical Mapping Dashboard (Closing out)**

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
- **Phase 3 Complete:** Merged `feat/api-models` and `feat/api-tasks-views` (`tasks.py`, `serializers.py`, `views.py`, `api/urls.py`, `config/urls.py`, Swagger docs at `/api/docs/`).
- **Phase 4 Complete (on `feat/frontend-dashboard`):** `src/types/api.ts`, `src/lib/api.ts`, `SourcePanel.tsx`, `MappingCanvas.tsx`, and `App.tsx` with live polling & report view.

## In Progress
- Testing end-to-end UI flow at `http://localhost:5173` and merging `feat/frontend-dashboard` to `main`.

## Next
1. End-to-end test from browser: connect MongoDB / drop CSV or JSONL → map in React Flow → Run Migration → inspect live report.
2. Add optional **Phase 5** enhancements:
   - Automated unit/integration tests (`pytest` + GitHub Actions CI)
   - Child-table array mapping UI in `MappingCanvas` (`4A` visual extractor)
   - Optional `psutil` CPU/RAM benchmark telemetry
   - PostgreSQL `COPY` staging-table loader benchmark vs `executemany` upsert.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/frontend-dashboard`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`, `feat/frontend-docker`, `feat/mapping-spec`, `feat/connector-base`, `feat/seed-mongo`, `feat/file-connectors`, `feat/migration-runner`, `feat/api-models`, `feat/api-tasks-views`, `feat/frontend-api-types`
- **PRs:** All Phase 1, Phase 2, Phase 3, and `feat/frontend-api-types` PRs merged
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- Approval for `uv add psutil` later when adding CPU/RAM benchmark telemetry to migration runs.
