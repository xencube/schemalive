"""SchemaLive CLI."""

from __future__ import annotations

import os
from pathlib import Path

import click

from schemalive import __version__
from schemalive.diff import diff_schemas, format_diff_text
from schemalive.introspect import introspect
from schemalive.render import render_diff_html, render_erd_html
from schemalive.snapshot import list_snapshots, load_snapshot, save_snapshot


def _resolve_url(url: str | None) -> str:
    """Return a database URL from the CLI flag or DATABASE_URL env var."""
    resolved = url or os.environ.get("DATABASE_URL")
    if not resolved:
        raise click.UsageError(
            "Database URL required. Pass --url or set DATABASE_URL environment variable."
        )
    return resolved


def _write_text_output(path: Path, content: str) -> None:
    """Write UTF-8 text to disk, creating parent directories when needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


@click.group()
@click.version_option(__version__, prog_name="schemalive")
def main() -> None:
    """SchemaLive — PostgreSQL ERD generator with snapshot diffing."""


@main.command()
@click.option("--url", envvar="DATABASE_URL", help="PostgreSQL connection URL")
@click.option("-o", "--output", type=click.Path(path_type=Path), default="schema.html")
@click.option("--schema", "schema_filter", help="Limit to a single schema (e.g. public)")
@click.option(
    "--include",
    multiple=True,
    help="Include tables whose name matches glob (e.g. user*). Applied after --schema.",
)
@click.option("--title", default="SchemaLive ERD", help="HTML page title")
def inspect(
    url: str | None,
    output: Path,
    schema_filter: str | None,
    include: tuple[str, ...],
    title: str,
) -> None:
    """Generate an interactive HTML ERD from a PostgreSQL database."""
    db_url = _resolve_url(url)
    include_list = list(include) if include else None

    click.echo(f"Introspecting {schema_filter or 'all schemas'}...", err=True)
    schema = introspect(db_url, schema_filter=schema_filter, include_patterns=include_list)

    if not schema.tables:
        raise click.ClickException("No tables found.")

    html = render_erd_html(schema, title=title)
    _write_text_output(output, html)
    click.echo(f"Wrote ERD for {len(schema.tables)} tables → {output}")


@main.group()
def snapshot() -> None:
    """Manage schema snapshots."""


@snapshot.command("save")
@click.argument("name")
@click.option("--url", envvar="DATABASE_URL", help="PostgreSQL connection URL")
@click.option("--schema", "schema_filter", help="Limit to a single schema")
@click.option(
    "--include",
    multiple=True,
    help="Include tables whose name matches glob. Applied after --schema.",
)
@click.option("--dir", "base_dir", type=click.Path(path_type=Path), default=None)
def snapshot_save(
    name: str,
    url: str | None,
    schema_filter: str | None,
    include: tuple[str, ...],
    base_dir: Path | None,
) -> None:
    """Save a schema snapshot."""
    db_url = _resolve_url(url)
    include_list = list(include) if include else None

    schema = introspect(db_url, schema_filter=schema_filter, include_patterns=include_list)
    try:
        path = save_snapshot(name, schema, url=db_url, base_dir=base_dir)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"Saved snapshot '{name}' ({len(schema.tables)} tables) → {path}")


@snapshot.command("list")
@click.option("--dir", "base_dir", type=click.Path(path_type=Path), default=None)
def snapshot_list(base_dir: Path | None) -> None:
    """List saved snapshots."""
    snapshots = list_snapshots(base_dir)
    if not snapshots:
        click.echo("No snapshots found.")
        return
    for s in snapshots:
        click.echo(f"  {s['name']:20} {s['tables']:3} tables  {s['created_at']}")


@snapshot.command("diff")
@click.argument("before")
@click.argument("after")
@click.option("-o", "--output", type=click.Path(path_type=Path), default=None)
@click.option(
    "--format",
    "fmt",
    type=click.Choice(["html", "text"]),
    default="html",
    help="Output format",
)
@click.option("--dir", "base_dir", type=click.Path(path_type=Path), default=None)
@click.option(
    "--fail-on-changes",
    is_flag=True,
    help="Exit with code 1 when the diff contains changes (useful in CI).",
)
def snapshot_diff(
    before: str,
    after: str,
    output: Path | None,
    fmt: str,
    base_dir: Path | None,
    fail_on_changes: bool,
) -> None:
    """Diff two schema snapshots."""
    try:
        before_record = load_snapshot(before, base_dir)
        after_record = load_snapshot(after, base_dir)
    except (FileNotFoundError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc

    diff = diff_schemas(before_record.schema, after_record.schema, before, after)

    if fmt == "text":
        text = format_diff_text(diff)
        if output:
            _write_text_output(output, text)
            click.echo(f"Wrote diff → {output}")
        else:
            click.echo(text)
    else:
        html = render_diff_html(diff)
        out_path = output or Path(f"diff-{before}-to-{after}.html")
        _write_text_output(out_path, html)
        click.echo(
            f"Diff: +{diff.summary['added']} / -{diff.summary['removed']} / "
            f"~{diff.summary['modified']} tables → {out_path}"
        )

    if fail_on_changes and diff.has_changes:
        raise click.ClickException("Schema changes detected.")


if __name__ == "__main__":
    main()
