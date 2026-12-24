from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from connectors.base import BaseSourceConnector, BaseTargetConnector
from mapping.planner import get_load_order
from mapping.schema import ColumnMapping, MigrationSpec, TableMapping

logger = logging.getLogger(__name__)


def _get_nested_value(doc: dict[str, Any], path: str) -> Any:
    """Safely traverse dot-notation paths (e.g. 'address.city'). Returns None if missing."""
    current: Any = doc
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def _apply_transform(value: Any, transform: str) -> Any:
    """Apply a column-level transform safely while preserving None."""
    if value is None or transform == "none":
        return value
    if transform == "to_string":
        return str(value)
    if isinstance(value, str):
        if transform == "trim":
            return value.strip()
        if transform == "lowercase":
            return value.lower()
        if transform == "uppercase":
            return value.upper()
    return value


def _map_record(record: dict[str, Any], columns: list[ColumnMapping]) -> dict[str, Any]:
    """Map a single source dict (document or array item) to a target SQL row dict."""
    row: dict[str, Any] = {}
    for col in columns:
        raw_value = _get_nested_value(record, col.source_field)
        if raw_value is None and col.default_value is not None:
            raw_value = col.default_value
        row[col.target_column] = _apply_transform(raw_value, col.transform)
    return row


def _validate_mapped_row(
    row: dict[str, Any], table_mapping: TableMapping
) -> str | None:
    """Return an error reason if the mapped row violates PK or NOT NULL rules, else None."""
    for col in table_mapping.columns:
        val = row.get(col.target_column)
        if col.primary_key and (val is None or val == ""):
            return f"Missing primary key column '{col.target_column}'"
        if not col.nullable and val is None:
            return f"Null value in non-nullable column '{col.target_column}'"
    return None


def _extract_rows_from_doc(
    doc: dict[str, Any],
    table_mapping: TableMapping,
    parent_pk_source_field: str | None = None,
) -> list[dict[str, Any]]:
    """
    Extract 0..N target SQL rows from a single source document.
    - Root table: returns 1 flattened row.
    - Child table (source_array_path set): returns 1 row per item in the array with parent FK attached.
    """
    if table_mapping.source_array_path is None:
        return [_map_record(doc, table_mapping.columns)]

    raw_array = _get_nested_value(doc, table_mapping.source_array_path)
    if not isinstance(raw_array, list) or not raw_array:
        return []

    parent_id = (
        _get_nested_value(doc, parent_pk_source_field)
        if parent_pk_source_field
        else None
    )

    extracted: list[dict[str, Any]] = []
    for item in raw_array:
        if not isinstance(item, dict):
            continue
        row = _map_record(item, table_mapping.columns)
        if table_mapping.parent_fk_column and parent_id is not None:
            row[table_mapping.parent_fk_column] = str(parent_id)
        extracted.append(row)
    return extracted


def run_migration(
    spec: MigrationSpec,
    source: BaseSourceConnector,
    target: BaseTargetConnector,
    on_progress: Callable[[dict[str, Any]], None] | None = None,
    quarantine_path: str | Path | None = None,
) -> dict[str, Any]:
    """
    Execute a full MigrationSpec in topological order (parents before children).
    Streams source batches, performs idempotent target upserts, quarantines invalid
    or failed rows to a JSONL dead-letter file, emits live progress callbacks, and
    returns a detailed execution report.
    """
    started_at = datetime.now(timezone.utc).isoformat()
    total_start = time.perf_counter()
    q_path = Path(quarantine_path) if quarantine_path else None
    quarantine_count = 0

    def _emit(payload: dict[str, Any]) -> None:
        if on_progress is not None:
            on_progress(payload)

    def _quarantine(table_name: str, reason: str, row: dict[str, Any]) -> None:
        nonlocal quarantine_count
        quarantine_count += 1
        if q_path is not None:
            q_path.parent.mkdir(parents=True, exist_ok=True)
            with q_path.open("a", encoding="utf-8") as qf:
                qf.write(
                    json.dumps(
                        {"table": table_name, "reason": reason, "row": row},
                        default=str,
                        ensure_ascii=False,
                    )
                    + "\n"
                )

    ordered_tables = get_load_order(spec)
    load_order_names = [t.target_table for t in ordered_tables]
    table_by_name = {t.target_table: t for t in ordered_tables}

    logger.info(
        "Starting migration '%s' (%s -> %s), batch_size=%d, load_order=%s",
        spec.name,
        spec.source_engine,
        spec.target_engine,
        spec.batch_size,
        load_order_names,
    )
    _emit(
        {
            "phase": "ensuring_tables",
            "message": f"Preparing target tables: {', '.join(load_order_names)}",
            "load_order": load_order_names,
            "current_table": None,
            "batches_processed": 0,
            "docs_read": 0,
            "rows_written": 0,
            "rows_skipped": 0,
            "quarantine_count": 0,
            "elapsed_seconds": 0.0,
            "rows_per_second": 0.0,
        }
    )

    try:
        for table_mapping in ordered_tables:
            target.ensure_table(table_mapping)
            logger.info("Ensured target table '%s' exists", table_mapping.target_table)

        table_stats: list[dict[str, Any]] = []
        total_docs_read = 0
        total_rows_written = 0
        total_rows_skipped = 0

        for table_mapping in ordered_tables:
            t_start = time.perf_counter()
            docs_read = 0
            batches_processed = 0
            rows_extracted = 0
            rows_written = 0
            rows_skipped = 0

            parent_pk_field: str | None = None
            if table_mapping.parent_table:
                parent_table = table_by_name[table_mapping.parent_table]
                pk_col = next((c for c in parent_table.columns if c.primary_key), None)
                if pk_col:
                    parent_pk_field = pk_col.source_field

            logger.info(
                "Loading table '%s' from collection '%s' (parent=%s)",
                table_mapping.target_table,
                table_mapping.source_collection,
                table_mapping.parent_table,
            )
            _emit(
                {
                    "phase": "loading_table",
                    "message": f"Loading '{table_mapping.target_table}' from '{table_mapping.source_collection}'...",
                    "load_order": load_order_names,
                    "current_table": table_mapping.target_table,
                    "batches_processed": 0,
                    "docs_read": 0,
                    "rows_written": 0,
                    "rows_skipped": 0,
                    "quarantine_count": quarantine_count,
                    "elapsed_seconds": 0.0,
                    "rows_per_second": 0.0,
                }
            )

            for batch in source.read_batches(
                collection=table_mapping.source_collection,
                batch_size=spec.batch_size,
            ):
                batches_processed += 1
                docs_read += len(batch)
                valid_rows: list[dict[str, Any]] = []

                for doc in batch:
                    extracted = _extract_rows_from_doc(
                        doc, table_mapping, parent_pk_field
                    )
                    if not extracted:
                        rows_skipped += 1
                        continue
                    rows_extracted += len(extracted)
                    for row in extracted:
                        err = _validate_mapped_row(row, table_mapping)
                        if err:
                            rows_skipped += 1
                            _quarantine(table_mapping.target_table, err, row)
                        else:
                            valid_rows.append(row)

                if valid_rows:
                    try:
                        rows_written += target.upsert_batch(table_mapping, valid_rows)
                    except Exception as batch_exc:
                        logger.warning(
                            "[%s] batch %d failed (%s); isolating row-by-row",
                            table_mapping.target_table,
                            batches_processed,
                            batch_exc,
                        )
                        for row in valid_rows:
                            try:
                                rows_written += target.upsert_batch(
                                    table_mapping, [row]
                                )
                            except Exception as row_exc:
                                rows_skipped += 1
                                _quarantine(
                                    table_mapping.target_table,
                                    str(row_exc),
                                    row,
                                )

                elapsed_so_far = time.perf_counter() - t_start
                rate = rows_written / elapsed_so_far if elapsed_so_far > 0 else 0

                _emit(
                    {
                        "phase": "loading_table",
                        "message": (
                            f"[{table_mapping.target_table}] batch {batches_processed}: "
                            f"{rows_written:,} rows written, {rows_skipped:,} skipped ({rate:,.0f} rows/s)"
                        ),
                        "load_order": load_order_names,
                        "current_table": table_mapping.target_table,
                        "batches_processed": batches_processed,
                        "docs_read": docs_read,
                        "rows_written": rows_written,
                        "rows_skipped": rows_skipped,
                        "quarantine_count": quarantine_count,
                        "elapsed_seconds": round(elapsed_so_far, 2),
                        "rows_per_second": round(rate, 1),
                    }
                )

                if batches_processed % 10 == 0:
                    logger.info(
                        "[%s] batch=%d docs_read=%d rows_written=%d skipped=%d (%.2fs, %.0f rows/s)",
                        table_mapping.target_table,
                        batches_processed,
                        docs_read,
                        rows_written,
                        rows_skipped,
                        elapsed_so_far,
                        rate,
                    )

            elapsed = time.perf_counter() - t_start
            rate = rows_written / elapsed if elapsed > 0 else 0

            table_report = {
                "table": table_mapping.target_table,
                "source_collection": table_mapping.source_collection,
                "parent_table": table_mapping.parent_table,
                "batches_processed": batches_processed,
                "docs_read": docs_read,
                "rows_extracted": rows_extracted,
                "rows_written": rows_written,
                "rows_skipped": rows_skipped,
                "elapsed_seconds": round(elapsed, 3),
                "rows_per_second": round(rate, 1),
            }
            table_stats.append(table_report)

            total_docs_read += docs_read
            total_rows_written += rows_written
            total_rows_skipped += rows_skipped

            logger.info(
                "Finished table '%s': docs_read=%d rows_written=%d skipped=%d in %.2fs (%.0f rows/s)",
                table_mapping.target_table,
                docs_read,
                rows_written,
                rows_skipped,
                elapsed,
                rate,
            )

        total_elapsed = time.perf_counter() - total_start
        finished_at = datetime.now(timezone.utc).isoformat()

        report = {
            "status": "success",
            "spec_name": spec.name,
            "source_engine": spec.source_engine,
            "target_engine": spec.target_engine,
            "started_at": started_at,
            "finished_at": finished_at,
            "total_elapsed_seconds": round(total_elapsed, 3),
            "load_order": load_order_names,
            "total_docs_read": total_docs_read,
            "total_rows_written": total_rows_written,
            "total_rows_skipped": total_rows_skipped,
            "quarantine_count": quarantine_count,
            "quarantine_file": str(q_path) if q_path and quarantine_count > 0 else None,
            "tables": table_stats,
        }
        _emit(
            {
                "phase": "complete",
                "message": (
                    f"Completed: {total_rows_written:,} rows written, "
                    f"{quarantine_count:,} quarantined in {total_elapsed:.2f}s"
                ),
                "load_order": load_order_names,
                "current_table": None,
                "docs_read": total_docs_read,
                "rows_written": total_rows_written,
                "rows_skipped": total_rows_skipped,
                "quarantine_count": quarantine_count,
                "elapsed_seconds": round(total_elapsed, 2),
                "rows_per_second": round(
                    total_rows_written / total_elapsed if total_elapsed > 0 else 0, 1
                ),
            }
        )
        logger.info(
            "Migration '%s' completed successfully: total_rows_written=%d quarantined=%d in %.2fs",
            spec.name,
            total_rows_written,
            quarantine_count,
            total_elapsed,
        )
        return report

    except Exception:
        logger.exception("Migration '%s' failed", spec.name)
        raise
