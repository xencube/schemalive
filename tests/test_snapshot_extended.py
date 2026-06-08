"""Tests for snapshot listing and rendering edge cases."""

from __future__ import annotations

import json

from schemalive.introspect import Column, ForeignKey, Index, Schema, Table
from schemalive.render import build_mermaid_erd
from schemalive.snapshot import list_snapshots, save_snapshot


def test_list_snapshots_skips_corrupt_files(tmp_path):
    save_snapshot("good", Schema(), base_dir=tmp_path)
    (tmp_path / "broken.json").write_text("{bad", encoding="utf-8")

    snapshots = list_snapshots(tmp_path)

    assert len(snapshots) == 1
    assert snapshots[0]["name"] == "good"


def test_build_mermaid_erd_deduplicates_identical_foreign_keys():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="orders",
                columns=[Column("id", "integer", False, None, True)],
                foreign_keys=[
                    ForeignKey("orders_user_id_fkey", ["user_id"], "public", "users", ["id"]),
                    ForeignKey("orders_user_id_fkey", ["user_id"], "public", "users", ["id"]),
                ],
            ),
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            ),
        ]
    )

    mermaid = build_mermaid_erd(schema)

    assert mermaid.count("orders_user_id_fkey") == 1


def test_save_snapshot_payload_is_valid_json(tmp_path):
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
                indexes=[Index("users_pkey", ["id"], True, "btree")],
            )
        ]
    )

    path = save_snapshot("v1", schema, base_dir=tmp_path)
    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["schema"]["tables"][0]["indexes"][0]["name"] == "users_pkey"
