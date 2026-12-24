from __future__ import annotations

from typing import Any

import psycopg
from psycopg import sql

from connectors.base import BaseTargetConnector
from mapping.schema import CanonicalType, TableMapping

CANONICAL_TO_PG: dict[CanonicalType, str] = {
    CanonicalType.STRING: "VARCHAR(255)",
    CanonicalType.TEXT: "TEXT",
    CanonicalType.INTEGER: "INTEGER",
    CanonicalType.BIGINT: "BIGINT",
    CanonicalType.FLOAT: "DOUBLE PRECISION",
    CanonicalType.DECIMAL: "NUMERIC(18, 4)",
    CanonicalType.BOOLEAN: "BOOLEAN",
    CanonicalType.DATE: "DATE",
    CanonicalType.DATETIME: "TIMESTAMPTZ",
    CanonicalType.UUID: "UUID",
    CanonicalType.JSON: "JSONB",
}


class PostgresTargetConnector(BaseTargetConnector):
    """Concrete SQL TargetConnector for PostgreSQL using psycopg 3."""

    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._conn: psycopg.Connection[Any] | None = None

    def connect(self) -> None:
        self._conn = psycopg.connect(self._dsn, autocommit=False)

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def _require_conn(self) -> psycopg.Connection[Any]:
        if self._conn is None:
            raise RuntimeError(
                "PostgresTargetConnector is not connected. Call connect() first."
            )
        return self._conn

    def ensure_table(self, table_mapping: TableMapping) -> None:
        conn = self._require_conn()

        column_defs: list[sql.Composable] = []
        pk_cols: list[sql.Identifier] = []

        for col in table_mapping.columns:
            pg_type = CANONICAL_TO_PG[col.target_type]
            parts: list[sql.Composable] = [
                sql.Identifier(col.target_column),
                sql.SQL(pg_type),
            ]
            if not col.nullable or col.primary_key:
                parts.append(sql.SQL("NOT NULL"))
            column_defs.append(sql.SQL(" ").join(parts))

            if col.primary_key:
                pk_cols.append(sql.Identifier(col.target_column))

        # Add parent foreign key column if this is a normalized child table (ADR-004)
        if table_mapping.parent_table and table_mapping.parent_fk_column:
            column_defs.append(
                sql.SQL("{} TEXT NOT NULL REFERENCES {} ON DELETE CASCADE").format(
                    sql.Identifier(table_mapping.parent_fk_column),
                    sql.Identifier(table_mapping.parent_table),
                )
            )

        if pk_cols:
            column_defs.append(
                sql.SQL("PRIMARY KEY ({})").format(sql.SQL(", ").join(pk_cols))
            )

        query = sql.SQL("CREATE TABLE IF NOT EXISTS {} ({})").format(
            sql.Identifier(table_mapping.target_table),
            sql.SQL(", ").join(column_defs),
        )

        with conn.cursor() as cur:
            cur.execute(query)
        conn.commit()

    def upsert_batch(
        self,
        table_mapping: TableMapping,
        rows: list[dict[str, Any]],
    ) -> int:
        if not rows:
            return 0

        conn = self._require_conn()

        col_names = [col.target_column for col in table_mapping.columns]
        if (
            table_mapping.parent_fk_column
            and table_mapping.parent_fk_column not in col_names
        ):
            col_names.append(table_mapping.parent_fk_column)

        pk_cols = [
            col.target_column for col in table_mapping.columns if col.primary_key
        ]
        update_cols = [name for name in col_names if name not in pk_cols]

        identifiers = [sql.Identifier(name) for name in col_names]
        placeholders = [sql.Placeholder() for _ in col_names]

        if update_cols:
            set_clause = sql.SQL(", ").join(
                sql.SQL("{} = EXCLUDED.{}").format(sql.Identifier(c), sql.Identifier(c))
                for c in update_cols
            )
            conflict_action = sql.SQL("DO UPDATE SET {}").format(set_clause)
        else:
            conflict_action = sql.SQL("DO NOTHING")

        query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) ON CONFLICT ({}) {}").format(
            sql.Identifier(table_mapping.target_table),
            sql.SQL(", ").join(identifiers),
            sql.SQL(", ").join(placeholders),
            sql.SQL(", ").join(sql.Identifier(c) for c in pk_cols),
            conflict_action,
        )

        values = [tuple(row.get(name) for name in col_names) for row in rows]

        with conn.cursor() as cur:
            cur.executemany(query, values)
        conn.commit()

        return len(values)
