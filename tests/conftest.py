"""Shared pytest helpers and fixtures."""

from __future__ import annotations

import os

import psycopg
import pytest

from schemalive.introspect import Column, Schema, Table

DEFAULT_DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://demo:demo@localhost:5433/bookstore",
)


def make_column(
    name: str,
    data_type: str,
    *,
    is_nullable: bool = False,
    default: str | None = None,
    is_primary_key: bool = False,
) -> Column:
    """Build a Column with keyword arguments for readable tests."""
    return Column(
        name=name,
        data_type=data_type,
        is_nullable=is_nullable,
        default=default,
        is_primary_key=is_primary_key,
    )


def make_table(name: str, *, schema: str = "public", columns: list[Column] | None = None) -> Table:
    """Build a Table with sensible defaults."""
    return Table(schema=schema, name=name, columns=columns or [])


def make_schema(*tables: Table) -> Schema:
    """Build a Schema from table fixtures."""
    return Schema(tables=list(tables))


@pytest.fixture(scope="session")
def database_url() -> str:
    """Return a reachable Postgres URL or skip integration tests."""
    try:
        with psycopg.connect(DEFAULT_DATABASE_URL, connect_timeout=2) as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        pytest.skip(f"PostgreSQL unavailable for integration tests: {exc}")
    return DEFAULT_DATABASE_URL
