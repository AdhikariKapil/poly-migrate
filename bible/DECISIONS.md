# poly-migrate — Architecture Decision Records (ADRs)

## ADR-001: Custom Adapter Pattern for NoSQL → SQL
- **Date:** 2026-12-24
- **Decision:** Build abstract `BaseSourceConnector` and `BaseTargetConnector` interfaces; implement `MongoSourceConnector` and `PostgresTargetConnector` as the first plugins.
- **Rationale:** Keeps the core mapping engine decoupled from specific databases (`O(N + M)` adapters instead of `O(N × M)` pairs) and maximizes learning of connector internals.
- **Alternatives Rejected:** `dlt` (data load tool) — faster to ship, but abstracts away core mechanics and reduces flexibility for arbitrary React Flow wiring.
- **Consequences:** We must define and test strict interface contracts, type mapping rules, and batch streaming behavior ourselves.

## ADR-002: React + TypeScript + React Flow (`@xyflow/react`)
- **Date:** 2026-12-24
- **Decision:** Use React + TypeScript + React Flow for the visual schema-mapping dashboard.
- **Rationale:** Schema mapping is a directed graph problem (collections/tables = nodes, fields/columns = handles, mappings = edges). React Flow is purpose-built for this and produces a clean JSON Mapping Spec.
- **Alternatives Rejected:** Python-only UIs (Streamlit/NiceGUI) — poor ergonomics for interactive drag-and-drop wiring.
- **Consequences:** Requires a separate `frontend/` Node/TS build step alongside the Python backend.

## ADR-003: Django + DRF (Control Plane) + Celery & Redis (Data Plane)
- **Date:** 2026-12-24
- **Decision:** Use Django + Django REST Framework for the API, metadata DB, and Admin UI, and Celery + Redis for asynchronous batch migration execution.
- **Rationale:** Strictly separates Control Plane (UI/API/specs/run history) from Data Plane (long-running, retriable, idempotent batch workers). Aligns with user's goal to deepen Django skills.
- **Alternatives Rejected:** Synchronous FastAPI threads (fails on large datasets and crashes); pure FastAPI (user explicitly prefers learning Django).
- **Consequences:** Requires Redis + Celery worker container in Docker Compose and careful separation between views/services/tasks to avoid circular imports.

## ADR-004: Flatten Embedded Objects + Extract Arrays to Child Tables
- **Date:** 2026-12-24
- **Decision:** Support flattening nested objects into columns and extracting arrays into normalized child tables linked by foreign keys.
- **Rationale:** Produces clean, portable 3NF relational schemas across any SQL dialect.
- **Alternatives Rejected:** Flatten + `JSONB` fallback — simpler, but Postgres-specific and less normalized.
- **Consequences:** Mapping Spec and execution engine must track parent→child table relationships and load in topological order.

## ADR-005: `uv` + Docker Compose for Local Development
- **Date:** 2026-12-24
- **Decision:** Use `uv` for all Python environment/dependency management (never `pip`) and Docker Compose for local services.
- **Rationale:** Reproducible, fast lockfiles (`uv.lock`) and isolated local infrastructure matching production topology.
- **Alternatives Rejected:** `pip` / bare-metal installs — slower and prone to environment drift.
- **Consequences:** All contributors run services via Docker Compose and Python commands via `uv run`.

## ADR-006: Monorepo + Split Compose (Self-Hosted First)
- **Date:** 2026-12-24
- **Decision:** Single monorepo (`backend/`, `frontend/`) with layered Compose files (`compose.yaml`, `compose.override.yaml`). Focus on self-hosted one-command Docker Compose first; defer multi-tenant SaaS complexity.
- **Rationale:** One-command onboarding (`docker compose up --build`) keeps the architecture focused on core data engineering without premature SaaS overhead (YAGNI).
- **Alternatives Rejected:** Multi-tenant SaaS from day one (adds unnecessary billing/tenant-isolation complexity); separate repos (adds version-sync friction).
- **Consequences:** `.env.example` must stay strictly updated as new variables are added, and secrets must never be committed.

## ADR-007: Unified Source Ingestion (MongoDB URL, JSON/JSONL, CSV)
- **Date:** 2026-12-24
- **Decision:** Support three frontend source input modes—live MongoDB URI, drag-and-drop JSON/JSONL file upload, and drag-and-drop CSV file upload—all implementing `BaseSourceConnector`.
- **Rationale:** Proves the Adapter Pattern works across both databases and flat files without changing the mapping engine or React Flow UI.
- **Alternatives Rejected:** Parsing uploaded files in browser memory (crashes on large datasets).
- **Consequences:** Uploaded files must be streamed to a temporary server-side volume path and cleaned up after migration.
