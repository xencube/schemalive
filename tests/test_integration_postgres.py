"""Integration tests against a live PostgreSQL database."""

from __future__ import annotations

import psycopg
import pytest

from schemalive.diff import diff_schemas
from schemalive.introspect import introspect
from schemalive.render import render_diff_html, render_erd_html
from schemalive.snapshot import load_snapshot, save_snapshot

pytestmark = pytest.mark.integration


def test_introspect_demo_database(database_url: str):
    schema = introspect(database_url)

    table_names = {table.name for table in schema.tables}
    assert "authors" in table_names
    assert "books" in table_names

    books = next(table for table in schema.tables if table.name == "books")
    assert any(column.name == "author_id" for column in books.columns)
    assert books.foreign_keys


def test_introspect_schema_filter(database_url: str):
    schema = introspect(database_url, schema_filter="public")

    assert schema.tables
    assert all(table.schema == "public" for table in schema.tables)


def test_introspect_include_glob(database_url: str):
    schema = introspect(database_url, include_patterns=["order*"])

    assert schema.tables
    assert all(table.name.startswith("order") for table in schema.tables)


def test_render_and_snapshot_roundtrip(database_url: str, tmp_path):
    schema = introspect(database_url)
    html = render_erd_html(schema, title="Integration ERD")

    assert "erDiagram" in html
    assert "authors" in html

    save_snapshot("live", schema, url=database_url, base_dir=tmp_path)
    record = load_snapshot("live", base_dir=tmp_path)

    assert record.name == "live"
    assert record.format_version == 1
    assert len(record.schema.tables) == len(schema.tables)


def test_snapshot_diff_after_migration(database_url: str, tmp_path):
    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS schemalive_probe")
        conn.commit()

    before = introspect(database_url)
    save_snapshot("before", before, base_dir=tmp_path)

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS schemalive_probe (
                    id SERIAL PRIMARY KEY,
                    note TEXT NOT NULL
                )
                """
            )
        conn.commit()

    try:
        after = introspect(database_url)
        save_snapshot("after", after, base_dir=tmp_path)

        diff = diff_schemas(before, after, "before", "after")
        html = render_diff_html(diff)

        assert diff.has_changes
        assert "schemalive_probe" in html
    finally:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cur:
                cur.execute("DROP TABLE IF EXISTS schemalive_probe")
            conn.commit()
