# poly-migrate — Project Memory

## Project Context
- Generic, plugin-based NoSQL → SQL migration platform with a graphical column-mapping dashboard.
- First test pair: MongoDB → PostgreSQL.
- Repo name: `poly-migrate`.

## Constraints
- Python dependencies managed exclusively with `uv` (never `pip`).
- Always ask before introducing ANY new tool, library, or dependency.
- Big architectural/stack/schema decisions require user confirmation before proceeding.
- Git workflow enforced: feature branch → conventional commits → PR with review checklist → merge.
- Industry-grade requirements: tests, CI/CD, logging/observability, idempotency, retries, quarantine/data quality, docs/ADRs, Docker, secrets hygiene, typing, linting.

## User Preferences
- Intern-level data engineer aiming for senior-level engineering depth.
- Explicitly wants to learn Django alongside data engineering patterns.
- Prefers full file contents ready to paste directly into Neovim (no diffs, no heredocs).

## Teaching Log
- **2026-12-24 — Requirements before tooling:** Define volume, freshness, failure modes, and consumers before picking tools.
- **2026-12-24 — Control Plane vs. Data Plane:** Decouple dashboard/API/metadata from heavy batch execution workers.
- **2026-12-24 — Adapter Pattern (`O(N + M)` vs `O(N × M)`):** Shared source/target interfaces prevent quadratic connector explosion.
- **2026-12-24 — Topological Load Order:** Normalized child tables (`4A`) require loading parents before children (and deleting children before parents).

## Glossary
- **Control Plane:** API, UI, mapping specs, job metadata, and run history.
- **Data Plane:** Background workers executing extract → validate → transform → upsert → quarantine.
- **Mapping Spec:** Versioned JSON/YAML document produced by React Flow and consumed by the migration engine.
- **Topological Order:** Ordering dependent table loads so every parent table is loaded before its child tables.

## Project-Specific Facts
- Name origin: *poly* (Greek *polýs*, "many") + *migrate* = many-to-many database migration.
- Core test stack: MongoDB (source), PostgreSQL (target), Redis (broker), Django/DRF, Celery, React + TS + React Flow.
