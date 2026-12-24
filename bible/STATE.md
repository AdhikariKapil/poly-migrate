# poly-migrate — Project State

## Current Phase
- **Phase 0: Initialization & Architecture Lock**

## Done
- Collected requirements for generic NoSQL → SQL migration platform with graphical column-mapping dashboard.
- Locked core architectural decisions (ADR-001 through ADR-005).
- Named repository: `poly-migrate`.
- Initialized `bible/` (`BIBLE.md`, `STATE.md`, `DECISIONS.md`, `MEMORY.md`).

## In Progress
- Creating local repository folder and committing `bible/` on branch `chore/init-bible`.

## Next
1. Agree on monorepo layout (`backend/`, `frontend/`, `docker-compose.yml`, `.github/workflows/`).
2. Confirm initial Python dependencies before running `uv init` and `uv add`.
3. Define the v1 **Declarative Mapping Spec JSON schema** (the contract between React Flow and Django/Celery).
4. Scaffold Docker Compose (MongoDB, PostgreSQL, Redis) and seed dirty MongoDB test data.

## Repo & Git/GitHub State
- **Repo name:** `poly-migrate`
- **Active branch:** `chore/init-bible`
- **Commits:** None yet
- **PRs:** None yet
- **CI:** Not configured yet

## Environment (No Secret Values)
- **Python manager:** `uv` (not yet initialized)
- **Services planned:** MongoDB, PostgreSQL, Redis, Django/DRF, Celery Worker, React + Vite + TS
- **Versions:** TBD on scaffold

## Open Questions
- Confirm monorepo directory structure (`backend/` + `frontend/`).
- Confirm initial Python package list for `uv` before installing.
