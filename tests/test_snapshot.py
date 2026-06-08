"""Tests for schema snapshot persistence."""

from __future__ import annotations

import json

import pytest

from schemalive.introspect import Column, Schema, Table
from schemalive.snapshot import load_snapshot, save_snapshot


def test_save_snapshot_rejects_path_components(tmp_path):
    with pytest.raises(ValueError, match="Invalid snapshot name"):
        save_snapshot("../escape", Schema(), base_dir=tmp_path)

    assert not (tmp_path.parent / "escape.json").exists()


def test_save_snapshot_redacts_password_with_url_parser(tmp_path):
    snapshot_path = save_snapshot(
        "v1",
        Schema(),
        url="postgresql://user:secret@[::1]:5432/db?sslmode=require",
        base_dir=tmp_path,
    )

    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))

    assert payload["source_url"] == "postgresql://user:***@[::1]:5432/db?sslmode=require"


def test_load_snapshot_roundtrip(tmp_path):
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            )
        ]
    )

    save_snapshot("v1", schema, base_dir=tmp_path)
    record = load_snapshot("v1", base_dir=tmp_path)

    assert record.created_at
    assert record.name == "v1"
    assert record.schema.tables[0].qualified_name == "public.users"
    assert record.schema.tables[0].columns[0].is_primary_key


def test_save_snapshot_persists_format_version(tmp_path):
    snapshot_path = save_snapshot("v1", Schema(), base_dir=tmp_path)
    payload = json.loads(snapshot_path.read_text(encoding="utf-8"))

    assert payload["format_version"] == 1


def test_load_snapshot_rejects_missing_schema(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text(json.dumps({"name": "empty"}), encoding="utf-8")

    with pytest.raises(ValueError, match="missing schema data"):
        load_snapshot("empty", base_dir=tmp_path)


def test_load_snapshot_rejects_invalid_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ValueError, match="not valid JSON"):
        load_snapshot("broken", base_dir=tmp_path)
