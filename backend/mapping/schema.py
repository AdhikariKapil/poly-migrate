from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class CanonicalType(StrEnum):
    """Dialect-agnostic SQL column types mapped by each TargetConnector."""

    STRING = "string"
    TEXT = "text"
    INTEGER = "integer"
    BIGINT = "bigint"
    FLOAT = "float"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    UUID = "uuid"
    JSON = "json"


class ColumnMapping(BaseModel):
    """Maps a single source field path (supports dot-notation flattening) to a SQL column."""

    source_field: str = Field(
        ..., min_length=1, description="Dot-notation path, e.g. 'address.city' or '_id'"
    )
    target_column: str = Field(..., min_length=1, pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")
    target_type: CanonicalType
    nullable: bool = True
    primary_key: bool = False
    default_value: str | int | float | bool | None = None
    transform: Literal["none", "trim", "lowercase", "uppercase", "to_string"] = "none"


class TableMapping(BaseModel):
    """Maps a NoSQL collection (or extracted nested array) to a target SQL table."""

    target_table: str = Field(..., min_length=1, pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")
    source_collection: str = Field(..., min_length=1)

    # Set only when extracting a nested array into a normalized child table (ADR-004)
    parent_table: str | None = Field(default=None, pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$")
    parent_fk_column: str | None = Field(
        default=None, pattern=r"^[a-zA-Z_][a-zA-Z0-9_]*$"
    )
    source_array_path: str | None = Field(default=None, min_length=1)

    columns: list[ColumnMapping] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_table_rules(self) -> TableMapping:
        # 1. All child-table fields must be provided together (or none at all)
        child_fields = (
            self.parent_table,
            self.parent_fk_column,
            self.source_array_path,
        )
        if any(child_fields) and not all(child_fields):
            raise ValueError(
                f"Table '{self.target_table}': parent_table, parent_fk_column, and "
                "source_array_path must all be set together for child tables."
            )

        # 2. Target column names must be unique within a table
        seen_cols: set[str] = set()
        for col in self.columns:
            if col.target_column in seen_cols:
                raise ValueError(
                    f"Duplicate target_column '{col.target_column}' in table '{self.target_table}'."
                )
            seen_cols.add(col.target_column)

        # 3. Every table must define at least one primary key column
        if not any(col.primary_key for col in self.columns):
            raise ValueError(
                f"Table '{self.target_table}' must have at least one column with primary_key=True."
            )

        return self


class MigrationSpec(BaseModel):
    """Top-level Declarative Mapping Spec produced by React Flow and executed by Celery."""

    version: Literal["1.0"] = "1.0"
    name: str = Field(..., min_length=1)
    source_engine: str = Field(..., min_length=1, examples=["mongodb"])
    target_engine: str = Field(..., min_length=1, examples=["postgresql"])
    batch_size: int = Field(default=1000, ge=1, le=50000)
    tables: list[TableMapping] = Field(..., min_length=1)

    @field_validator("source_engine", "target_engine")
    @classmethod
    def normalize_engine_name(cls, value: str) -> str:
        return value.strip().lower()

    @model_validator(mode="after")
    def validate_table_graph(self) -> MigrationSpec:
        table_names = [t.target_table for t in self.tables]
        if len(table_names) != len(set(table_names)):
            raise ValueError("Duplicate target_table names found in MigrationSpec.")

        table_set = set(table_names)
        for table in self.tables:
            if table.parent_table is not None:
                if table.parent_table == table.target_table:
                    raise ValueError(
                        f"Table '{table.target_table}' cannot be its own parent."
                    )
                if table.parent_table not in table_set:
                    raise ValueError(
                        f"Child table '{table.target_table}' references unknown "
                        f"parent_table '{table.parent_table}'."
                    )

        return self
