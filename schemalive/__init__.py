"""SchemaLive — PostgreSQL schema ERD generator with snapshot diffing."""

from schemalive.diff import SchemaDiff, diff_schemas, format_diff_text
from schemalive.introspect import Column, ForeignKey, Index, Schema, Table, introspect
from schemalive.render import build_mermaid_erd, render_diff_html, render_erd_html
from schemalive.snapshot import SnapshotRecord, load_snapshot, save_snapshot

__version__ = "0.1.0"

__all__ = [
    "Column",
    "ForeignKey",
    "Index",
    "Schema",
    "SchemaDiff",
    "SnapshotRecord",
    "Table",
    "__version__",
    "build_mermaid_erd",
    "diff_schemas",
    "format_diff_text",
    "introspect",
    "load_snapshot",
    "render_diff_html",
    "render_erd_html",
    "save_snapshot",
]
