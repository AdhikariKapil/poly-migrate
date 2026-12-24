from __future__ import annotations

import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from connectors.base import BaseSourceConnector, SourceField, SourceSchema
from connectors.mongo.source import _flatten_document, _infer_bson_type


def _coerce_csv_scalar(value: str | None) -> Any:
    """Convert raw CSV text into a best-effort Python scalar for schema inference."""
    if value is None:
        return None
    stripped = value.strip()
    if stripped == "":
        return None
    lower = stripped.lower()
    if lower in ("true", "false"):
        return lower == "true"
    try:
        return int(stripped)
    except ValueError:
        pass
    try:
        return float(stripped)
    except ValueError:
        pass
    return stripped


def _build_schema_from_docs(
    collection: str,
    docs: Iterator[dict[str, Any]],
    sample_size: int,
    estimated_count: int,
) -> SourceSchema:
    field_types: dict[str, set[str]] = {}
    field_is_array: dict[str, bool] = {}
    field_samples: dict[str, list[Any]] = {}

    for idx, doc in enumerate(docs):
        if idx >= sample_size:
            break
        for path, value, is_array in _flatten_document(doc):
            value_type = _infer_bson_type(value)
            field_types.setdefault(path, set()).add(value_type)
            field_is_array[path] = field_is_array.get(path, False) or is_array

            samples = field_samples.setdefault(path, [])
            if value is not None and not is_array and len(samples) < 3:
                samples.append(str(value)[:80])

    fields: list[SourceField] = []
    for path in sorted(field_types.keys()):
        types = field_types[path]
        nullable = "null" in types
        non_null_types = sorted(t for t in types if t != "null")
        inferred_type = (
            "mixed"
            if len(non_null_types) > 1
            else (non_null_types[0] if non_null_types else "null")
        )
        fields.append(
            SourceField(
                path=path,
                inferred_type=inferred_type,
                nullable=nullable,
                is_array=field_is_array[path],
                sample_values=field_samples.get(path, []),
            )
        )

    return SourceSchema(
        collection=collection,
        estimated_count=estimated_count,
        fields=fields,
    )


class JsonSourceConnector(BaseSourceConnector):
    """SourceConnector for uploaded .json (array/object) and .jsonl/.ndjson files."""

    def __init__(self, file_path: str | Path) -> None:
        self._path = Path(file_path)
        self._collection_name = self._path.stem

    def connect(self) -> None:
        if not self._path.exists() or not self._path.is_file():
            raise FileNotFoundError(f"JSON source file not found: {self._path}")

    def close(self) -> None:
        # Files are opened and closed cleanly per iterator/context
        return None

    def list_collections(self) -> list[str]:
        return [self._collection_name]

    def _iter_documents(self) -> Iterator[dict[str, Any]]:
        suffix = self._path.suffix.lower()
        if suffix in (".jsonl", ".ndjson"):
            with self._path.open("r", encoding="utf-8") as f:
                for line in f:
                    stripped = line.strip()
                    if stripped:
                        yield json.loads(stripped)
        else:
            with self._path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        yield item
            elif isinstance(data, dict):
                yield data
            else:
                raise ValueError(
                    "JSON file must contain an object or an array of objects."
                )

    def _count_records(self) -> int:
        return sum(1 for _ in self._iter_documents())

    def infer_schema(self, collection: str, sample_size: int = 500) -> SourceSchema:
        estimated = self._count_records()
        return _build_schema_from_docs(
            collection=self._collection_name,
            docs=self._iter_documents(),
            sample_size=sample_size,
            estimated_count=estimated,
        )

    def read_batches(
        self,
        collection: str,
        batch_size: int = 1000,
    ) -> Iterator[list[dict[str, Any]]]:
        batch: list[dict[str, Any]] = []
        for doc in self._iter_documents():
            batch.append(doc)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch


class CsvSourceConnector(BaseSourceConnector):
    """SourceConnector for uploaded .csv files."""

    def __init__(self, file_path: str | Path) -> None:
        self._path = Path(file_path)
        self._collection_name = self._path.stem

    def connect(self) -> None:
        if not self._path.exists() or not self._path.is_file():
            raise FileNotFoundError(f"CSV source file not found: {self._path}")

    def close(self) -> None:
        return None

    def list_collections(self) -> list[str]:
        return [self._collection_name]

    def _iter_rows(self) -> Iterator[dict[str, Any]]:
        with self._path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                yield {
                    k: _coerce_csv_scalar(v) for k, v in row.items() if k is not None
                }

    def _count_rows(self) -> int:
        with self._path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            next(reader, None)  # skip header
            return sum(1 for _ in reader)

    def infer_schema(self, collection: str, sample_size: int = 500) -> SourceSchema:
        estimated = self._count_rows()
        return _build_schema_from_docs(
            collection=self._collection_name,
            docs=self._iter_rows(),
            sample_size=sample_size,
            estimated_count=estimated,
        )

    def read_batches(
        self,
        collection: str,
        batch_size: int = 1000,
    ) -> Iterator[list[dict[str, Any]]]:
        batch: list[dict[str, Any]] = []
        for row in self._iter_rows():
            batch.append(row)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        if batch:
            yield batch
