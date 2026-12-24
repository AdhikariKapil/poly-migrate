# poly-migrate — Project State

## Current Phase
- **Phase 5 — Multi-Engine Destinations (MySQL Default, MSSQL Option) & Local DB Shipping**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-007).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).
- Confirmed monorepo layout (`backend/`, `frontend/`, root `compose.yaml` + `compose.override.yaml`).
- Approved initial `uv` backend dependency batch + `packaging`.
- **Phase 1–4 Complete:**
  - `feat/mapping-spec`, `feat/connector-base`, `feat/seed-mongo`, `feat/file-connectors`, `feat/migration-runner`
  - Verified **1,100,000 rows migrated MongoDB → PostgreSQL in 63.65s** (~17k–20.2k rows/s, 0 skipped).
  - Full DRF API (`specs`, `jobs`, `upload`, `inspect-schema`, `migrations/trigger`, `seed-mongo`, Swagger at `/api/docs/`).
  - React Flow dashboard (`SourcePanel.tsx`, `MappingCanvas.tsx`, `App.tsx`).
- **API Source, Custom DSN & Preview (`feat/api-source-and-target-preview`):**
  - Added `ApiJsonSourceConnector` (`backend/connectors/api/source.py`).
  - Added `POST /api/preview-source/` and `POST /api/preview-target/`.
  - Added fullscreen preview modal with **JSON / Table** toggle and sticky headers (`Escape` to close).
- **Symmetric Target Exports, Quarantine DLQ & Shared Volume (`feat/target-exports-and-ui`):**
  - Added `CsvTargetConnector` and `JsonlTargetConnector` (`backend/connectors/files/target.py`).
  - Added **Quarantine / Dead-Letter Queue (DLQ)** row validation + batch-failure row-by-row isolation in `backend/migrations_engine/runner.py`.
  - Added `GET /api/jobs/<job_id>/download/` (`JobFileDownloadView`) for CSV/JSONL exports and `quarantine.jsonl`.
  - Mounted shared `poly_migrate_exports:/tmp/poly_migrate_exports` volume across `backend` and `celery-worker` in `compose.yaml`.
  - Wired `onTargetChange` in `SourcePanel.tsx` / `App.tsx` so destination switches sync immediately.

## In Progress
- **Switching default destination to MySQL** and adding **MSSQL** as a hardcoded option.
- **Client shipping mode:** Running directly against **local host databases** (non-Docker DBs).

## Next
1. **Approve & install drivers:** `uv add pymysql pymssql` inside `backend/`.
2. **Add connectors:**
   - `backend/connectors/mysql/target.py` (`MySQLTargetConnector`)
   - `backend/connectors/mssql/target.py` (`MsSqlTargetConnector`)
3. **Switch default destination:** Update `MigrationJob.TargetMode` default to `mysql` in `models.py`, `tasks.py`, `serializers.py`, `SourcePanel.tsx`, and `App.tsx`.
4. **Local DB shipping setup:** Provide local (non-Docker) run commands + `.env.example` targeting `127.0.0.1` for MySQL, MSSQL, and MongoDB.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `feat/target-exports-and-ui` (ready to commit & branch `feat/mysql-mssql-local`)
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (Python 3.12)
- **Approved backend deps:** `django`, `djangorestframework`, `django-environ`, `drf-spectacular`, `django-cors-headers`, `psycopg[binary]`, `pymongo`, `celery`, `redis`, `django-redis`, `pydantic`, `packaging`
- **Pending approval:** `pymysql` (MySQL), `pymssql` (MSSQL)
- **Frontend deps (approved):** `react`, `typescript`, `vite`, `@xyflow/react`
- **Target Modes:** `mysql` (new default), `mssql`, `postgresql`, `csv_export`, `jsonl_export`
