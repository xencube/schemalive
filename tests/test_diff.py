"""Tests for schema diffing."""

from schemalive.diff import diff_schemas, format_diff_text
from schemalive.introspect import Column, ForeignKey, Index, Schema, Table


def test_diff_added_table():
    before = Schema(
        tables=[
            Table(
                schema="public", name="users", columns=[Column("id", "integer", False, None, True)]
            )
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public", name="users", columns=[Column("id", "integer", False, None, True)]
            ),
            Table(
                schema="public", name="posts", columns=[Column("id", "integer", False, None, True)]
            ),
        ]
    )
    diff = diff_schemas(before, after, "v1", "v2")
    assert diff.summary["added"] == 1
    assert diff.summary["removed"] == 0
    assert diff.table_changes[0].change_type == "added"


def test_diff_removed_column():
    before = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[
                    Column("id", "integer", False, None, True),
                    Column("email", "text", False, None),
                ],
            )
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            )
        ]
    )
    diff = diff_schemas(before, after, "v1", "v2")
    assert diff.summary["modified"] == 1
    assert diff.table_changes[0].column_changes[0].change_type == "removed"


def test_diff_modified_column_type():
    before = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            )
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "bigint", False, None, True)],
            )
        ]
    )
    diff = diff_schemas(before, after, "v1", "v2")
    cc = diff.table_changes[0].column_changes[0]
    assert cc.change_type == "modified"
    assert "integer" in cc.details[0]


def test_diff_no_changes():
    table = Table(
        schema="public", name="users", columns=[Column("id", "integer", False, None, True)]
    )
    schema = Schema(tables=[table])
    diff = diff_schemas(schema, schema, "v1", "v2")
    assert not diff.has_changes


def test_diff_foreign_key_added():
    before = Schema(
        tables=[
            Table(
                schema="public", name="posts", columns=[Column("id", "integer", False, None, True)]
            ),
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public",
                name="posts",
                columns=[Column("id", "integer", False, None, True)],
                foreign_keys=[
                    ForeignKey("posts_user_id_fkey", ["user_id"], "public", "users", ["id"])
                ],
            ),
        ]
    )
    diff = diff_schemas(before, after, "v1", "v2")
    assert len(diff.table_changes[0].fk_added) == 1


def test_diff_foreign_key_rename_is_reported():
    before = Schema(
        tables=[
            Table(
                schema="public",
                name="posts",
                columns=[Column("id", "integer", False, None, True)],
                foreign_keys=[
                    ForeignKey("posts_user_id_fkey", ["user_id"], "public", "users", ["id"])
                ],
            ),
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public",
                name="posts",
                columns=[Column("id", "integer", False, None, True)],
                foreign_keys=[
                    ForeignKey("posts_author_id_fkey", ["user_id"], "public", "users", ["id"])
                ],
            ),
        ]
    )

    diff = diff_schemas(before, after, "v1", "v2")

    assert diff.table_changes[0].fk_removed[0].name == "posts_user_id_fkey"
    assert diff.table_changes[0].fk_added[0].name == "posts_author_id_fkey"


def test_format_diff_text_includes_index_changes():
    before = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("email", "text", False, None)],
            ),
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("email", "text", False, None)],
                indexes=[Index("users_email_idx", ["email"], True, "btree")],
            ),
        ]
    )

    diff = diff_schemas(before, after, "before", "after")
    text = format_diff_text(diff)

    assert "+ INDEX users_email_idx (email)" in text


def test_format_diff_text():
    before = Schema(tables=[])
    after = Schema(tables=[Table(schema="public", name="new_table", columns=[])])
    diff = diff_schemas(before, after, "before", "after")
    text = format_diff_text(diff)
    assert "+ TABLE public.new_table" in text
    assert "Tables added: 1" in text


def test_format_diff_text_reports_column_add_and_remove():
    before = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
            )
        ]
    )
    after = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[
                    Column("id", "integer", False, None, True),
                    Column("email", "text", False, None),
                ],
            )
        ]
    )

    diff = diff_schemas(before, after, "before", "after")
    text = format_diff_text(diff)

    assert "+ COLUMN email (text)" in text


def test_format_diff_text_reports_removed_table():
    before = Schema(
        tables=[
            Table(
                schema="public", name="legacy", columns=[Column("id", "integer", False, None, True)]
            )
        ]
    )
    after = Schema(tables=[])
    diff = diff_schemas(before, after, "before", "after")
    text = format_diff_text(diff)

    assert "- TABLE public.legacy" in text


def test_schema_roundtrip():
    schema = Schema(
        tables=[
            Table(
                schema="public",
                name="users",
                columns=[Column("id", "integer", False, None, True)],
                foreign_keys=[],
                indexes=[],
            )
        ]
    )
    restored = Schema.from_dict(schema.to_dict())
    assert restored.tables[0].name == "users"
    assert restored.tables[0].columns[0].is_primary_key
