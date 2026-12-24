# poly-migrate — Project State

## Current Phase
- **Phase 2: Core Data Contract & Connectors (Closing out)**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-007).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging`.
- Scoped commercialization to self-hosted Docker Compose first (no multi-tenant SaaS for now).
- **Phase 1 Complete:** All 6 Docker services running and healthy; merged to `main`.
- Merged `feat/mapping-spec`, `feat/connector-base`, `feat/seed-mongo` (verified 1.1M docs in 52.08s), and `feat/file-connectors` (`JsonSourceConnector`, `CsvSourceConnector`).

## In Progress
- Branch `feat/migration-runner`: adding `backend/migrations_engine/runner.py` and verifying live MongoDB → PostgreSQL end-to-end migration.

## Next
1. Start **Phase 3: Django/DRF Control Plane API (`backend/api/`)**:
   - Models (`MigrationJob`, `SavedMappingSpec`)
   - Endpoints for MongoDB URL connect, JSON/CSV file upload, schema inference, dynamic seeding, and Celery migration triggers
2. Start **Phase 4: React Flow Graphical Mapping Dashboard (`frontend/`)**.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/migration-runner`
- **Merged to `main`:** `chore/init-bible`, `feat/scaffold-docker`, `feat/backend-docker-config`, `feat/frontend-scaffold`, `feat/frontend-docker`, `feat/mapping-spec`, `feat/connector-base`, `feat/seed-mongo`, `feat/file-connectors`
- **PRs:** All Phase 1 & Phase 2 connector/seed PRs merged
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Services in `compose.yaml`:** `postgres` (`postgres:16-alpine`), `mongodb` (`mongo:7`), `redis` (`redis:7-alpine`), `backend`, `celery-worker`, `frontend` (`node:22-alpine`)

## Open Questions
- Approval for `uv add psutil` later when adding CPU/RAM benchmark telemetry to migration runs.
