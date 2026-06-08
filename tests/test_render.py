"""Tests for HTML rendering."""

from schemalive.introspect import Column, Index, Schema, Table
from schemalive.render import build_mermaid_erd, render_erd_html


def test_build_mermaid_erd():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[
                    Column("id", "integer", False, None, True),
                    Column("email", "character varying", False, None),
                ],
            ),
            Table(
                schema="public",
                name="posts",
                columns=[Column("id", "integer", False, None, True)],
            ),
        ]
    )
    mermaid = build_mermaid_erd(schema)
    assert "erDiagram" in mermaid
    assert "users" in mermaid
    assert "PK" in mermaid


def test_build_mermaid_erd_uses_schema_qualified_ids():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            ),
            Table(
                schema="auth",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            ),
        ]
    )

    mermaid = build_mermaid_erd(schema)

    assert "public_users {" in mermaid
    assert "auth_users {" in mermaid


def test_build_mermaid_erd_sanitizes_special_characters():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="user-profiles",
                columns=[Column("2fa-enabled", "boolean", True, None)],
            )
        ]
    )

    mermaid = build_mermaid_erd(schema)

    assert "public_user_profiles {" in mermaid
    assert "2fa_enabled" in mermaid


def test_render_erd_html():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            )
        ]
    )
    html = render_erd_html(schema, title="Test ERD")
    assert "Test ERD" in html
    assert "public.users" in html
    assert "mermaid" in html


def test_render_erd_html_includes_indexes():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("email", "text", False, None)],
                indexes=[Index("users_email_idx", ["email"], True, "btree")],
            )
        ]
    )

    html = render_erd_html(schema)

    assert "users_email_idx" in html
    assert "unique" in html
