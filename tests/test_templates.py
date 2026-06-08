"""Tests for HTML template rendering."""

from schemalive.diff import diff_schemas
from schemalive.render import render_diff_html, render_erd_html
from tests.conftest import make_column, make_schema, make_table


def test_render_diff_html_includes_shared_theme():
    before = make_schema(
        make_table("users", columns=[make_column("id", "integer", is_primary_key=True)])
    )
    after = make_schema(
        make_table("users", columns=[make_column("id", "integer", is_primary_key=True)]),
        make_table("posts", columns=[make_column("id", "integer", is_primary_key=True)]),
    )
    diff = diff_schemas(before, after, "v1", "v2")

    html = render_diff_html(diff)

    assert "--bg: #0f1419" in html
    assert "public.posts" in html
    assert "Tables added" in html


def test_render_diff_html_reports_no_changes():
    schema = make_schema(
        make_table("users", columns=[make_column("id", "integer", is_primary_key=True)])
    )
    diff = diff_schemas(schema, schema, "v1", "v2")

    html = render_diff_html(diff)

    assert "No schema changes detected" in html


def test_render_erd_html_includes_shared_theme():
    schema = make_schema(
        make_table("users", columns=[make_column("id", "integer", is_primary_key=True)])
    )

    html = render_erd_html(schema, title="Theme Test")

    assert "--accent: #3b82f6" in html
    assert "Theme Test" in html
    assert "mermaid" in html
