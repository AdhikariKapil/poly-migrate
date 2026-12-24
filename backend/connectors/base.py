from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from mapping.schema import TableMapping


@dataclass(frozen=True)
class SourceField:
    """A single inferred field from a NoSQL source collection (supports dot-notation paths)."""

    path: str
    inferred_type: str
    nullable: bool = True
    is_array: bool = False
    sample_values: list[Any] = field(default_factory=list)


@dataclass(frozen=True)
class SourceSchema:
    """Canonical schema summary returned by any SourceConnector for the React Flow dashboard."""

    collection: str
    estimated_count: int
    fields: list[SourceField]


class BaseSourceConnector(ABC):
    """Contract every NoSQL source plugin (MongoDB, DynamoDB, etc.) must implement."""

    @abstractmethod
    def connect(self) -> None:
        """Open connection to the source database."""

    @abstractmethod
    def close(self) -> None:
        """Cleanly close source connections and release resources."""

    @abstractmethod
    def list_collections(self) -> list[str]:
        """Return available collections / tables / containers in the source database."""

    @abstractmethod
    def infer_schema(self, collection: str, sample_size: int = 500) -> SourceSchema:
        """Sample documents and return a canonical SourceSchema."""

    @abstractmethod
    def read_batches(
        self,
        collection: str,
        batch_size: int = 1000,
    ) -> Iterator[list[dict[str, Any]]]:
        """Stream documents in bounded batches to keep worker memory flat."""

    def __enter__(self) -> BaseSourceConnector:
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()


class BaseTargetConnector(ABC):
    """Contract every SQL target plugin (PostgreSQL, MySQL, SQLite, etc.) must implement."""

    @abstractmethod
    def connect(self) -> None:
        """Open connection to the target SQL database."""

    @abstractmethod
    def close(self) -> None:
        """Cleanly close target connections and release resources."""

    @abstractmethod
    def ensure_table(self, table_mapping: TableMapping) -> None:
        """Idempotently create the target table (and parent FK if applicable)."""

    @abstractmethod
    def upsert_batch(
        self,
        table_mapping: TableMapping,
        rows: list[dict[str, Any]],
    ) -> int:
        """Idempotently insert or update a batch of rows; return number of rows written."""

    def __enter__(self) -> BaseTargetConnector:
        self.connect()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
