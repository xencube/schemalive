"""Unit tests for introspection query assembly."""

from __future__ import annotations

from unittest.mock import patch

from schemalive.introspect import (
    Column,
    ForeignKey,
    Index,
    Schema,
    Table,
    _fetch_columns,
    _fetch_foreign_keys,
    _fetch_indexes,
    _fetch_primary_keys,
    _fetch_tables,
    introspect,
)


class _FakeCursor:
    def __init__(self, rows: list[tuple]) -> None:
        self._rows = rows

    def __enter__(self) -> _FakeCursor:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def execute(self, _query: str, _params: object = None) -> None:
        return None

    def fetchall(self) -> list[tuple]:
        return self._rows


class _FakeConnection:
    def __init__(self, rows_by_call: list[list[tuple]]) -> None:
        self._rows_by_call = rows_by_call
        self._call = 0

    def cursor(self) -> _FakeCursor:
        rows = self._rows_by_call[self._call]
        self._call += 1
        return _FakeCursor(rows)

    def __enter__(self) -> _FakeConnection:
        return self

    def __exit__(self, *_args: object) -> None:
        return None


def test_fetch_tables_applies_schema_filter():
    conn = _FakeConnection([[]])
    tables = _fetch_tables(conn, schema_filter="public", include_patterns=None)  # type: ignore[arg-type]
    assert tables == []


def test_fetch_tables_applies_include_glob():
    conn = _FakeConnection([[("public", "users"), ("public", "orders")]])
    tables = _fetch_tables(conn, schema_filter=None, include_patterns=["order*"])  # type: ignore[arg-type]
    assert [table.name for table in tables] == ["orders"]


def test_fetch_primary_keys_groups_by_table():
    conn = _FakeConnection([[("public.users", "id"), ("public.users", "tenant_id")]])
    result = _fetch_primary_keys(conn, ["public.users"])  # type: ignore[arg-type]
    assert result["public.users"] == {"id", "tenant_id"}


def test_fetch_columns_preserves_order():
    conn = _FakeConnection(
        [
            [
                ("public.users", "id", "integer", False, None),
                ("public.users", "email", "text", True, None),
            ]
        ]
    )
    columns = _fetch_columns(conn, ["public.users"])  # type: ignore[arg-type]
    assert [column.name for column in columns["public.users"]] == ["id", "email"]


def test_fetch_foreign_keys_builds_composite_keys():
    conn = _FakeConnection(
        [
            [
                (
                    "public.orders",
                    "orders_customer_fkey",
                    "customer_id",
                    "public",
                    "customers",
                    "id",
                    1,
                ),
                (
                    "public.orders",
                    "orders_customer_fkey",
                    "account_id",
                    "public",
                    "customers",
                    "account_id",
                    2,
                ),
            ]
        ]
    )
    fks = _fetch_foreign_keys(conn, ["public.orders"])  # type: ignore[arg-type]
    assert fks["public.orders"][0].columns == ["customer_id", "account_id"]
    assert fks["public.orders"][0].referenced_columns == ["id", "account_id"]


def test_fetch_indexes_builds_column_lists():
    conn = _FakeConnection([[("public.users", "users_email_idx", "email", True, "btree", 1)]])
    indexes = _fetch_indexes(conn, ["public.users"])  # type: ignore[arg-type]
    assert indexes["public.users"][0].name == "users_email_idx"
    assert indexes["public.users"][0].columns == ["email"]


def test_introspect_merges_catalog_results():
    users = Table(schema="public", name="users")
    columns = {
        "public.users": [Column(name="id", data_type="integer", is_nullable=False, default=None)]
    }
    foreign_keys = {
        "public.users": [
            ForeignKey("users_pkey", ["id"], "public", "users", ["id"]),
        ]
    }
    indexes = {
        "public.users": [Index("users_email_idx", ["email"], True, "btree")],
    }

    with patch("schemalive.introspect.psycopg.connect") as connect:
        connect.return_value = _FakeConnection([])
        with patch("schemalive.introspect._fetch_tables", return_value=[users]):
            with patch(
                "schemalive.introspect._fetch_primary_keys", return_value={"public.users": {"id"}}
            ):
                with patch("schemalive.introspect._fetch_columns", return_value=columns):
                    with patch(
                        "schemalive.introspect._fetch_foreign_keys", return_value=foreign_keys
                    ):
                        with patch("schemalive.introspect._fetch_indexes", return_value=indexes):
                            schema = introspect("postgresql://example")

    assert isinstance(schema, Schema)
    table = schema.tables[0]
    assert table.columns[0].is_primary_key
    assert table.foreign_keys[0].name == "users_pkey"
    assert table.indexes[0].method == "btree"


def test_introspect_returns_empty_schema_when_no_tables():
    with patch("schemalive.introspect.psycopg.connect") as connect:
        connect.return_value = _FakeConnection([])
        with patch("schemalive.introspect._fetch_tables", return_value=[]):
            schema = introspect("postgresql://example")

    assert schema.tables == []
