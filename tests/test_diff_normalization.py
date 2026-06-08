"""Tests for diff normalization helpers."""

from schemalive.diff import (
    _data_types_equivalent,
    _defaults_equivalent,
    _normalize_data_type,
    _normalize_default,
    diff_schemas,
)
from tests.conftest import make_column, make_schema, make_table


def test_normalize_data_type_aliases():
    assert _normalize_data_type("character varying") == "varchar"
    assert _normalize_data_type("CHARACTER VARYING") == "varchar"
    assert _normalize_data_type("integer") == "integer"


def test_data_types_equivalent_for_aliases():
    assert _data_types_equivalent("character varying", "varchar")
    assert not _data_types_equivalent("integer", "bigint")


def test_normalize_default_strips_type_cast():
    assert _normalize_default("'pending'::character varying") == "'pending'"
    assert _normalize_default("NULL") is None
    assert _normalize_default(None) is None


def test_defaults_equivalent_ignores_cast_suffix():
    assert _defaults_equivalent("'pending'::character varying", "'pending'")
    assert _defaults_equivalent("NULL", None)


def test_diff_ignores_alias_only_type_change():
    before = make_schema(
        make_table(
            "users",
            columns=[make_column("email", "character varying", is_nullable=False)],
        )
    )
    after = make_schema(
        make_table(
            "users",
            columns=[make_column("email", "varchar", is_nullable=False)],
        )
    )

    diff = diff_schemas(before, after, "v1", "v2")

    assert not diff.has_changes


def test_diff_ignores_default_cast_only_change():
    before = make_schema(
        make_table(
            "orders",
            columns=[
                make_column(
                    "status",
                    "character varying",
                    default="'pending'::character varying",
                )
            ],
        )
    )
    after = make_schema(
        make_table(
            "orders",
            columns=[make_column("status", "character varying", default="'pending'")],
        )
    )

    diff = diff_schemas(before, after, "v1", "v2")

    assert not diff.has_changes
