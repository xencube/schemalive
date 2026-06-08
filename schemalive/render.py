"""HTML rendering for ERD and diff reports."""

from __future__ import annotations

import re

from jinja2 import Environment, PackageLoader, select_autoescape

from schemalive.diff import SchemaDiff
from schemalive.introspect import Schema

_MERMAID_IDENTIFIER_RE = re.compile(r"[^0-9A-Za-z_]+")


def _template_env() -> Environment:
    """Create a package-aware template environment.

    PackageLoader keeps template lookup working from editable installs, wheels,
    and other import locations without depending on a filesystem path.
    """
    return Environment(
        loader=PackageLoader("schemalive", "templates"),
        autoescape=select_autoescape(["html", "xml"]),
    )


def build_mermaid_erd(schema: Schema) -> str:
    """Generate Mermaid erDiagram syntax from schema."""
    lines = ["erDiagram"]

    for table in schema.tables:
        entity = _mermaid_id(table.qualified_name)
        lines.append(f"    {entity} {{")
        for col in table.columns:
            type_label = _mermaid_type(col.data_type)
            column_name = _mermaid_id(col.name)
            pk = " PK" if col.is_primary_key else ""
            lines.append(f"        {type_label} {column_name}{pk}")
        lines.append("    }")

    seen_rels: set[tuple[str, str, str]] = set()
    for table in schema.tables:
        for fk in table.foreign_keys:
            from_id = _mermaid_id(table.qualified_name)
            to_id = _mermaid_id(f"{fk.referenced_schema}.{fk.referenced_table}")
            label = fk.name[:30].replace('"', "'")
            key = (from_id, to_id, label)
            if key in seen_rels:
                continue
            seen_rels.add(key)
            lines.append(f'    {from_id} }}o--|| {to_id} : "{label}"')

    return "\n".join(lines)


def render_erd_html(schema: Schema, title: str = "SchemaLive ERD") -> str:
    """Render an interactive ERD page for a schema snapshot."""
    env = _template_env()
    template = env.get_template("erd.html")
    mermaid = build_mermaid_erd(schema)
    return template.render(
        title=title,
        mermaid=mermaid,
        tables=schema.tables,
        table_count=len(schema.tables),
    )


def render_diff_html(diff: SchemaDiff) -> str:
    """Render an HTML report for a schema diff."""
    env = _template_env()
    template = env.get_template("diff.html")
    return template.render(
        diff=diff,
        summary=diff.summary,
        has_changes=diff.has_changes,
    )


def _mermaid_id(name: str) -> str:
    """Convert database identifiers into Mermaid-safe names."""
    normalized = _MERMAID_IDENTIFIER_RE.sub("_", name).strip("_")
    if not normalized:
        return "unnamed"
    if normalized[0].isdigit():
        return f"t_{normalized}"
    return normalized


def _mermaid_type(pg_type: str) -> str:
    """Map PostgreSQL types to Mermaid-friendly short labels."""
    mapping = {
        "integer": "int",
        "bigint": "bigint",
        "smallint": "int",
        "character varying": "string",
        "text": "text",
        "boolean": "bool",
        "timestamp without time zone": "timestamp",
        "timestamp with time zone": "timestamptz",
        "date": "date",
        "numeric": "decimal",
        "double precision": "float",
        "real": "float",
        "uuid": "uuid",
        "jsonb": "json",
        "json": "json",
    }
    normalized_type = pg_type.lower()
    return mapping.get(normalized_type, normalized_type.replace(" ", "_")[:12])
