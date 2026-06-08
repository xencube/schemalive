"""Additional CLI coverage tests."""

from __future__ import annotations

from click.testing import CliRunner

from schemalive.cli import main
from schemalive.introspect import Column, Schema, Table
from schemalive.snapshot import save_snapshot


def test_inspect_requires_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    runner = CliRunner()
    result = runner.invoke(main, ["inspect"])

    assert result.exit_code != 0
    assert "Database URL required" in result.output


def test_inspect_reports_empty_schema(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://demo/demo")
    monkeypatch.setattr("schemalive.cli.introspect", lambda *_args, **_kwargs: Schema())

    runner = CliRunner()
    result = runner.invoke(main, ["inspect"])

    assert result.exit_code != 0
    assert "No tables found" in result.output


def test_snapshot_list_empty(tmp_path):
    runner = CliRunner()
    result = runner.invoke(main, ["snapshot", "list", "--dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "No snapshots found" in result.output


def test_snapshot_list_shows_saved_snapshots(tmp_path):
    save_snapshot(
        "v1",
        Schema(tables=[Table(schema="public", name="users", columns=[])]),
        base_dir=tmp_path,
    )

    runner = CliRunner()
    result = runner.invoke(main, ["snapshot", "list", "--dir", str(tmp_path)])

    assert result.exit_code == 0
    assert "v1" in result.output


def test_snapshot_save_rejects_invalid_name(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://demo/demo")
    monkeypatch.setattr(
        "schemalive.cli.introspect",
        lambda *_args, **_kwargs: Schema(
            tables=[
                Table(
                    schema="public",
                    name="users",
                    columns=[Column("id", "integer", False, None, True)],
                )
            ]
        ),
    )

    runner = CliRunner()
    result = runner.invoke(main, ["snapshot", "save", "../bad"])

    assert result.exit_code != 0
    assert "Invalid snapshot name" in result.output


def test_snapshot_diff_html_output(tmp_path):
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

    output = tmp_path / "reports" / "changes.html"
    runner = CliRunner()
    result = runner.invoke(
        main,
        ["snapshot", "diff", "before", "after", "--dir", str(tmp_path), "-o", str(output)],
    )

    assert result.exit_code == 0
    assert output.exists()
    assert "Schema Diff" in output.read_text(encoding="utf-8")
