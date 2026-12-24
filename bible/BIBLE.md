# poly-migrate — Project Bible (Entry File)

## Project Summary
**poly-migrate** (*poly* = many, *migrate* = move data) is an industry-grade, plugin-based **NoSQL → SQL Migration & Visual Schema Mapping Platform**.
- **First test pair:** MongoDB → PostgreSQL
- **Design goal:** Extensible to any NoSQL source and any SQL target via a unified Adapter Pattern and a declarative JSON Mapping Specification.
- **Visual dashboard:** React + TypeScript + React Flow (`@xyflow/react`) canvas to inspect inferred NoSQL schemas, define target SQL tables/columns, and graphically wire column mappings.

## Current Phase & State Snapshot
- **Phase:** 0 — Initialization & Architecture Lock
- **Status:** Core architecture approved (`1A`, `2A`, `3 Django/DRF/Celery`, `4A`). No application code written yet.
- **Branch:** `chore/init-bible`

## Decisions Index
- **ADR-001:** Custom Adapter Pattern for NoSQL → SQL (`O(N + M)` plugins)
- **ADR-002:** React + TypeScript + React Flow (`@xyflow/react`) for graphical column mapping
- **ADR-003:** Django + DRF (Control Plane) + Celery & Redis (Data Plane)
- **ADR-004:** Flatten embedded objects + extract arrays into normalized child tables with FKs
- **ADR-005:** `uv` for Python env/deps + Docker Compose for local orchestration

## Memory Index
- User role, learning goals, stack preferences, workflow rules, and teaching log (`bible/MEMORY.md`).

## FILE REQUEST LIST
When starting a fresh AI session with this file, request:
- `bible/STATE.md`
- `bible/DECISIONS.md`
- `bible/MEMORY.md`
