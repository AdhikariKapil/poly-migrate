from __future__ import annotations

import json
import urllib.request
from collections.abc import Iterator
from typing import Any

from connectors.base import BaseSourceConnector, SourceSchema
from connectors.files.source import _build_schema_from_docs


def _extract_records(
    payload: Any, json_path: str | None = None
) -> list[dict[str, Any]]:
    """Extract a list of dicts from an API JSON response."""
    current = payload
    if json_path:
        for part in json_path.split("."):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return []

    if isinstance(current, list):
        return [item for item in current if isinstance(item, dict)]
    if isinstance(current, dict):
        # Auto-unwrap common envelope keys if no json_path was provided
        for key in ("results", "data", "items", "records"):
            if isinstance(current.get(key), list):
                return [item for item in current[key] if isinstance(item, dict)]
        return [current]
    return []


class ApiJsonSourceConnector(BaseSourceConnector):
    """SourceConnector for HTTP/HTTPS JSON API endpoints."""

    def __init__(
        self,
        url: str,
        json_path: str | None = None,
        collection_name: str = "api_data",
        timeout: int = 30,
    ) -> None:
        self._url = url
        self._json_path = json_path
        self._collection_name = collection_name
        self._timeout = timeout
        self._cached_records: list[dict[str, Any]] | None = None

    def connect(self) -> None:
        if not self._url.startswith(("http://", "https://")):
            raise ValueError("API URL must start with http:// or https://")

    def close(self) -> None:
        self._cached_records = None

    def _fetch_records(self) -> list[dict[str, Any]]:
        if self._cached_records is not None:
            return self._cached_records

        req = urllib.request.Request(
            self._url,
            headers={"Accept": "application/json", "User-Agent": "poly-migrate/0.1"},
        )
        with urllib.request.urlopen(req, timeout=self._timeout) as resp:
            raw = resp.read().decode("utf-8")
        payload = json.loads(raw)
        self._cached_records = _extract_records(payload, self._json_path)
        return self._cached_records

    def list_collections(self) -> list[str]:
        return [self._collection_name]

    def infer_schema(self, collection: str, sample_size: int = 500) -> SourceSchema:
        records = self._fetch_records()
        return _build_schema_from_docs(
            collection=self._collection_name,
            docs=iter(records),
            sample_size=sample_size,
            estimated_count=len(records),
        )

    def read_batches(
        self,
        collection: str,
        batch_size: int = 1000,
    ) -> Iterator[list[dict[str, Any]]]:
        records = self._fetch_records()
        for i in range(0, len(records), batch_size):
            yield records[i : i + batch_size]
