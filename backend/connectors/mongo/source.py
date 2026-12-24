from __future__ import annotations

from collections.abc import Iterator
from datetime import date, datetime
from typing import Any

from bson import ObjectId
from pymongo import MongoClient
from pymongo.database import Database

from connectors.base import BaseSourceConnector, SourceField, SourceSchema


def _infer_bson_type(value: Any) -> str:
    """Map Python/BSON runtime values to clean canonical type names for the dashboard."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    if isinstance(value, (datetime, date)):
        return "datetime"
    if isinstance(value, ObjectId):
        return "object_id"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return "string"


def _flatten_document(
    doc: dict[str, Any],
    prefix: str = "",
) -> list[tuple[str, Any, bool]]:
    """
    Recursively extract (field_path, sample_value, is_array) tuples from a document.
    - Nested dicts become dot-notation paths: 'address.city'
    - Lists of dicts expose inner keys as: 'items[].sku'
    """
    extracted: list[tuple[str, Any, bool]] = []

    for key, value in doc.items():
        path = f"{prefix}.{key}" if prefix else key

        if isinstance(value, dict) and value:
            extracted.extend(_flatten_document(value, prefix=path))
        elif isinstance(value, list):
            extracted.append((path, value, True))
            for item in value[:3]:  # Sample first few items in array
                if isinstance(item, dict) and item:
                    extracted.extend(_flatten_document(item, prefix=f"{path}[]"))
        else:
            extracted.append((path, value, False))

    return extracted


class MongoSourceConnector(BaseSourceConnector):
    """Concrete NoSQL SourceConnector for MongoDB."""

    def __init__(self, uri: str, database: str) -> None:
        self._uri = uri
        self._database_name = database
        self._client: MongoClient[dict[str, Any]] | None = None
        self._db: Database[dict[str, Any]] | None = None

    def connect(self) -> None:
        self._client = MongoClient(self._uri, serverSelectionTimeoutMS=5000)
        # Force an immediate connection check (MongoClient is lazy)
        self._client.admin.command("ping")
        self._db = self._client[self._database_name]

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None

    def _require_db(self) -> Database[dict[str, Any]]:
        if self._db is None:
            raise RuntimeError(
                "MongoSourceConnector is not connected. Call connect() first."
            )
        return self._db

    def list_collections(self) -> list[str]:
        db = self._require_db()
        return sorted(db.list_collection_names())

    def infer_schema(self, collection: str, sample_size: int = 500) -> SourceSchema:
        db = self._require_db()
        col = db[collection]
        estimated_count = col.estimated_document_count()

        field_types: dict[str, set[str]] = {}
        field_is_array: dict[str, bool] = {}
        field_samples: dict[str, list[Any]] = {}

        for doc in col.find().limit(sample_size):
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

    def read_batches(
        self,
        collection: str,
        batch_size: int = 1000,
    ) -> Iterator[list[dict[str, Any]]]:
        db = self._require_db()
        cursor = db[collection].find().batch_size(batch_size)

        batch: list[dict[str, Any]] = []
        for doc in cursor:
            batch.append(doc)
            if len(batch) >= batch_size:
                yield batch
                batch = []

        if batch:
            yield batch
