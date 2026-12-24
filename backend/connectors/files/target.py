from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from connectors.base import BaseTargetConnector
from mapping.schema import TableMapping


def _serialize_csv_value(value: Any) -> Any:
    """Convert nested or non-scalar values into CSV-safe strings."""
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, default=str, ensure_ascii=False)
    return value


class CsvTargetConnector(BaseTargetConnector):
    """TargetConnector that streams mapped rows into <output_dir>/<table>.csv."""

    def __init__(self, output_dir: str | Path) -> None:
        self._output_dir = Path(output_dir)
        self._fieldnames_by_table: dict[str, list[str]] = {}
        self.output_files: dict[str, str] = {}

    def connect(self) -> None:
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        return None

    def _table_path(self, table_name: str) -> Path:
        return self._output_dir / f"{table_name}.csv"

    def ensure_table(self, table_mapping: TableMapping) -> None:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        path = self._table_path(table_mapping.target_table)
        fieldnames = [col.target_column for col in table_mapping.columns]
        if (
            table_mapping.parent_fk_column
            and table_mapping.parent_fk_column not in fieldnames
        ):
            fieldnames.append(table_mapping.parent_fk_column)

        self._fieldnames_by_table[table_mapping.target_table] = fieldnames
        self.output_files[table_mapping.target_table] = str(path)

        with path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

    def upsert_batch(
        self,
        table_mapping: TableMapping,
        rows: list[dict[str, Any]],
    ) -> int:
        if not rows:
            return 0

        path = self._table_path(table_mapping.target_table)
        fieldnames = self._fieldnames_by_table.get(table_mapping.target_table)
        if not fieldnames:
            fieldnames = list(rows[0].keys())
            self._fieldnames_by_table[table_mapping.target_table] = fieldnames

        with path.open("a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
            for row in rows:
                writer.writerow(
                    {k: _serialize_csv_value(row.get(k)) for k in fieldnames}
                )

        return len(rows)


class JsonlTargetConnector(BaseTargetConnector):
    """TargetConnector that streams mapped rows into <output_dir>/<table>.jsonl."""

    def __init__(self, output_dir: str | Path) -> None:
        self._output_dir = Path(output_dir)
        self.output_files: dict[str, str] = {}

    def connect(self) -> None:
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def close(self) -> None:
        return None

    def _table_path(self, table_name: str) -> Path:
        return self._output_dir / f"{table_name}.jsonl"

    def ensure_table(self, table_mapping: TableMapping) -> None:
        self._output_dir.mkdir(parents=True, exist_ok=True)
        path = self._table_path(table_mapping.target_table)
        self.output_files[table_mapping.target_table] = str(path)
        # Create/truncate target file for a clean export
        path.write_text("", encoding="utf-8")

    def upsert_batch(
        self,
        table_mapping: TableMapping,
        rows: list[dict[str, Any]],
    ) -> int:
        if not rows:
            return 0

        path = self._table_path(table_mapping.target_table)
        with path.open("a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, default=str, ensure_ascii=False) + "\n")

        return len(rows)
