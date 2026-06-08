"""Tests for schema introspection helpers."""

from schemalive.introspect import Table, _filter_tables_by_name


def test_filter_tables_by_name_matches_glob_patterns():
    tables = [
        Table(schema="public", name="users"),
        Table(schema="public", name="orders"),
        Table(schema="public", name="order_items"),
    ]

    filtered = _filter_tables_by_name(tables, ["order*"])

    assert [table.name for table in filtered] == ["orders", "order_items"]


def test_filter_tables_by_name_returns_all_when_no_patterns():
    tables = [Table(schema="public", name="users")]

    assert _filter_tables_by_name(tables, None) == tables
