"""Tests for the SchemaLive CLI."""

from __future__ import annotations

from click.testing import CliRunner

from schemalive.cli import main
from schemalive.introspect import Column, Schema, Table
from schemalive.snapshot import save_snapshot


def test_snapshot_diff_fail_on_changes(tmp_path):
    before = Schema(
        tables=[
            Table(
                schema="public", name="users", columns=[Column("id", "integer", False, None, True)]
            )
        ]
    )
    after = Schema(tables=[])

    save_snapshot("before", before, base_dir=tmp_path)
    save_snapshot("after", after, base_dir=tmp_path)

    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "snapshot",
            "diff",
            "before",
            "after",
            "--format",
            "text",
            "--dir",
            str(tmp_path),
            "--fail-on-changes",
        ],
    )

    assert result.exit_code != 0
    assert "Schema changes detected" in result.output


def test_snapshot_diff_no_fail_when_unchanged(tmp_path):
    schema = Schema(
        tables=[
            Table(
                schema="public", name="users", columns=[Column("id", "integer", False, None, True)]
            )
        ]
    )

    save_snapshot("v1", schema, base_dir=tmp_path)
    save_snapshot("v2", schema, base_dir=tmp_path)

    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "snapshot",
            "diff",
            "v1",
            "v2",
            "--format",
            "text",
            "--dir",
            str(tmp_path),
            "--fail-on-changes",
        ],
    )

    assert result.exit_code == 0


def test_inspect_writes_nested_output(tmp_path, monkeypatch):
    schema = Schema(
        tables=[
            Table(
                schema="public", name="users", columns=[Column("id", "integer", False, None, True)]
            )
        ]
    )
    monkeypatch.setattr("schemalive.cli.introspect", lambda *_args, **_kwargs: schema)

    output = tmp_path / "reports" / "schema.html"
    runner = CliRunner()
    result = runner.invoke(main, ["inspect", "--url", "postgresql://demo/demo", "-o", str(output)])

    assert result.exit_code == 0
    assert output.exists()
    assert "users" in output.read_text(encoding="utf-8")
