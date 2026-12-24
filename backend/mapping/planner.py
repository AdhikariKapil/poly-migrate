from __future__ import annotations

from graphlib import CycleError, TopologicalSorter

from mapping.schema import MigrationSpec, TableMapping


class CircularDependencyError(ValueError):
    """Raised when table parent-child relationships contain a cycle."""


def get_load_order(spec: MigrationSpec) -> list[TableMapping]:
    """
    Return tables ordered so every parent table is loaded BEFORE its child tables.

    Raises:
        CircularDependencyError: If a cycle exists (e.g., A -> B -> A).
    """
    table_by_name: dict[str, TableMapping] = {
        table.target_table: table for table in spec.tables
    }

    sorter: TopologicalSorter[str] = TopologicalSorter()

    for table in spec.tables:
        if table.parent_table is not None:
            # table.target_table depends on table.parent_table
            sorter.add(table.target_table, table.parent_table)
        else:
            # Root table with no parent dependency
            sorter.add(table.target_table)

    try:
        ordered_names = list(sorter.static_order())
    except CycleError as exc:
        raise CircularDependencyError(
            f"Circular parent_table dependency detected: {exc}"
        ) from exc

    return [table_by_name[name] for name in ordered_names]


def get_delete_order(spec: MigrationSpec) -> list[TableMapping]:
    """Return tables ordered for safe deletion/rollback (children BEFORE parents)."""
    return list(reversed(get_load_order(spec)))
