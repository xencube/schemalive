"""PostgreSQL schema introspection via information_schema and pg_catalog."""

from __future__ import annotations

from dataclasses import dataclass, field
from fnmatch import fnmatch
from typing import Any, TypeAlias

import psycopg

SerializedSchema: TypeAlias = dict[str, Any]


@dataclass
class Column:
    """Column metadata needed for rendering and snapshot diffs."""

    name: str
    data_type: str
    is_nullable: bool
    default: str | None
    is_primary_key: bool = False


@dataclass
class ForeignKey:
    """Foreign-key relationship from one table to another."""

    name: str
    columns: list[str]
    referenced_schema: str
    referenced_table: str
    referenced_columns: list[str]


@dataclass
class Index:
    """Column-backed PostgreSQL index metadata."""

    name: str
    columns: list[str]
    is_unique: bool
    method: str


@dataclass
class Table:
    """A database table plus its introspected children."""

    schema: str
    name: str
    columns: list[Column] = field(default_factory=list)
    foreign_keys: list[ForeignKey] = field(default_factory=list)
    indexes: list[Index] = field(default_factory=list)

    @property
    def qualified_name(self) -> str:
        return f"{self.schema}.{self.name}"


@dataclass
class Schema:
    """A serializable collection of database tables."""

    tables: list[Table] = field(default_factory=list)

    def to_dict(self) -> SerializedSchema:
        """Convert the schema into stable JSON-compatible primitives."""
        return {
            "tables": [
                {
                    "schema": t.schema,
                    "name": t.name,
                    "columns": [
                        {
                            "name": c.name,
                            "data_type": c.data_type,
                            "is_nullable": c.is_nullable,
                            "default": c.default,
                            "is_primary_key": c.is_primary_key,
                        }
                        for c in t.columns
                    ],
                    "foreign_keys": [
                        {
                            "name": fk.name,
                            "columns": fk.columns,
                            "referenced_schema": fk.referenced_schema,
                            "referenced_table": fk.referenced_table,
                            "referenced_columns": fk.referenced_columns,
                        }
                        for fk in t.foreign_keys
                    ],
                    "indexes": [
                        {
                            "name": idx.name,
                            "columns": idx.columns,
                            "is_unique": idx.is_unique,
                            "method": idx.method,
                        }
                        for idx in t.indexes
                    ],
                }
                for t in self.tables
            ]
        }

    @classmethod
    def from_dict(cls, data: SerializedSchema) -> Schema:
        """Restore a Schema from a snapshot payload."""
        tables = []
        for t in data.get("tables", []):
            table = Table(schema=t["schema"], name=t["name"])
            table.columns = [Column(**c) for c in t.get("columns", [])]
            table.foreign_keys = [ForeignKey(**fk) for fk in t.get("foreign_keys", [])]
            table.indexes = [Index(**idx) for idx in t.get("indexes", [])]
            tables.append(table)
        return cls(tables=tables)


def introspect(
    url: str,
    schema_filter: str | None = None,
    include_patterns: list[str] | None = None,
) -> Schema:
    """Introspect a PostgreSQL database and return a deterministic Schema."""
    with psycopg.connect(url) as conn:
        tables = _fetch_tables(conn, schema_filter, include_patterns)
        if not tables:
            return Schema()

        pk_map = _fetch_primary_keys(conn, [t.qualified_name for t in tables])
        columns_map = _fetch_columns(conn, [t.qualified_name for t in tables])
        fk_map = _fetch_foreign_keys(conn, [t.qualified_name for t in tables])
        idx_map = _fetch_indexes(conn, [t.qualified_name for t in tables])

        for table in tables:
            qname = table.qualified_name
            pks = pk_map.get(qname, set())
            table.columns = columns_map.get(qname, [])
            for col in table.columns:
                col.is_primary_key = col.name in pks
            table.foreign_keys = fk_map.get(qname, [])
            table.indexes = idx_map.get(qname, [])

        return Schema(tables=sorted(tables, key=lambda t: t.qualified_name))


def _fetch_tables(
    conn: psycopg.Connection,
    schema_filter: str | None,
    include_patterns: list[str] | None,
) -> list[Table]:
    """List user tables from information_schema, then apply optional filters."""
    query = """
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_type = 'BASE TABLE'
          AND table_schema NOT IN ('pg_catalog', 'information_schema')
    """
    params: list[str] = []
    if schema_filter:
        query += " AND table_schema = %s"
        params.append(schema_filter)

    query += " ORDER BY table_schema, table_name"

    with conn.cursor() as cur:
        cur.execute(query, params)
        rows = cur.fetchall()

    tables = [Table(schema=r[0], name=r[1]) for r in rows]

    return _filter_tables_by_name(tables, include_patterns)


def _filter_tables_by_name(
    tables: list[Table],
    include_patterns: list[str] | None,
) -> list[Table]:
    """Apply CLI glob filters to table names, preserving database order."""
    if not include_patterns:
        return tables
    return [table for table in tables if any(fnmatch(table.name, p) for p in include_patterns)]


def _fetch_primary_keys(
    conn: psycopg.Connection, qualified_names: list[str]
) -> dict[str, set[str]]:
    """Map qualified table names to their primary-key column names."""
    if not qualified_names:
        return {}

    query = """
        SELECT n.nspname || '.' || c.relname AS qname, a.attname
        FROM pg_index i
        JOIN pg_class c ON c.oid = i.indrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = ANY(i.indkey)
        WHERE i.indisprimary
          AND n.nspname || '.' || c.relname = ANY(%s)
    """
    result: dict[str, set[str]] = {}
    with conn.cursor() as cur:
        cur.execute(query, (qualified_names,))
        for qname, col in cur.fetchall():
            result.setdefault(qname, set()).add(col)
    return result


def _fetch_columns(conn: psycopg.Connection, qualified_names: list[str]) -> dict[str, list[Column]]:
    """Load column metadata in ordinal order for each requested table."""
    if not qualified_names:
        return {}

    query = """
        SELECT table_schema || '.' || table_name AS qname,
               column_name,
               data_type,
               is_nullable = 'YES',
               column_default
        FROM information_schema.columns
        WHERE table_schema || '.' || table_name = ANY(%s)
        ORDER BY ordinal_position
    """
    result: dict[str, list[Column]] = {}
    with conn.cursor() as cur:
        cur.execute(query, (qualified_names,))
        for qname, name, dtype, nullable, default in cur.fetchall():
            result.setdefault(qname, []).append(
                Column(
                    name=name,
                    data_type=dtype,
                    is_nullable=nullable,
                    default=default,
                )
            )
    return result


def _fetch_foreign_keys(
    conn: psycopg.Connection, qualified_names: list[str]
) -> dict[str, list[ForeignKey]]:
    """Load foreign keys from pg_catalog, preserving composite column order."""
    if not qualified_names:
        return {}

    query = """
        SELECT
            source_ns.nspname || '.' || source_table.relname AS qname,
            constraint_row.conname AS fk_name,
            source_column.attname AS column_name,
            target_ns.nspname AS ref_schema,
            target_table.relname AS ref_table,
            target_column.attname AS ref_column,
            key_columns.ordinality
        FROM pg_constraint constraint_row
        JOIN pg_class source_table ON source_table.oid = constraint_row.conrelid
        JOIN pg_namespace source_ns ON source_ns.oid = source_table.relnamespace
        JOIN pg_class target_table ON target_table.oid = constraint_row.confrelid
        JOIN pg_namespace target_ns ON target_ns.oid = target_table.relnamespace
        JOIN unnest(constraint_row.conkey, constraint_row.confkey)
            WITH ORDINALITY AS key_columns(source_attnum, target_attnum, ordinality)
            ON true
        JOIN pg_attribute source_column
            ON source_column.attrelid = source_table.oid
            AND source_column.attnum = key_columns.source_attnum
        JOIN pg_attribute target_column
            ON target_column.attrelid = target_table.oid
            AND target_column.attnum = key_columns.target_attnum
        WHERE constraint_row.contype = 'f'
          AND source_ns.nspname || '.' || source_table.relname = ANY(%s)
        ORDER BY qname, fk_name, key_columns.ordinality
    """
    raw: dict[str, dict[str, dict[str, Any]]] = {}
    with conn.cursor() as cur:
        cur.execute(query, (qualified_names,))
        for qname, fk_name, col, ref_schema, ref_table, ref_col, _ in cur.fetchall():
            bucket = raw.setdefault(qname, {}).setdefault(
                fk_name,
                {
                    "columns": [],
                    "referenced_schema": ref_schema,
                    "referenced_table": ref_table,
                    "referenced_columns": [],
                },
            )
            bucket["columns"].append(col)
            bucket["referenced_columns"].append(ref_col)

    result: dict[str, list[ForeignKey]] = {}
    for qname, fks in raw.items():
        result[qname] = [ForeignKey(name=name, **data) for name, data in sorted(fks.items())]
    return result


def _fetch_indexes(conn: psycopg.Connection, qualified_names: list[str]) -> dict[str, list[Index]]:
    """Load non-primary indexes and their column order for each table."""
    if not qualified_names:
        return {}

    query = """
        SELECT
            n.nspname || '.' || t.relname AS qname,
            i.relname AS index_name,
            a.attname AS column_name,
            ix.indisunique,
            am.amname AS method,
            array_position(ix.indkey, a.attnum) AS col_order
        FROM pg_class t
        JOIN pg_namespace n ON n.oid = t.relnamespace
        JOIN pg_index ix ON t.oid = ix.indrelid
        JOIN pg_class i ON i.oid = ix.indexrelid
        JOIN pg_am am ON i.relam = am.oid
        JOIN pg_attribute a ON a.attrelid = t.oid AND a.attnum = ANY(ix.indkey)
        WHERE NOT ix.indisprimary
          AND n.nspname || '.' || t.relname = ANY(%s)
        ORDER BY index_name, col_order
    """
    raw: dict[str, dict[str, Any]] = {}
    with conn.cursor() as cur:
        cur.execute(query, (qualified_names,))
        for qname, idx_name, col, is_unique, method, _ in cur.fetchall():
            bucket = raw.setdefault(qname, {}).setdefault(
                idx_name,
                {"columns": [], "is_unique": is_unique, "method": method},
            )
            bucket["columns"].append(col)

    result: dict[str, list[Index]] = {}
    for qname, idxs in raw.items():
        result[qname] = [Index(name=name, **data) for name, data in sorted(idxs.items())]
    return result
