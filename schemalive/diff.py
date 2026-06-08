"""Schema diffing between two snapshots."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, TypeAlias

from schemalive.introspect import Column, ForeignKey, Index, Schema, Table

ColumnChangeType: TypeAlias = Literal["added", "removed", "modified"]
TableChangeType: TypeAlias = Literal["added", "removed", "modified"]
ForeignKeyDiffKey: TypeAlias = tuple[str, tuple[str, ...], str, str, tuple[str, ...]]
IndexDiffKey: TypeAlias = tuple[str, tuple[str, ...], bool, str]

# Canonical aliases for information_schema data_type strings.
_DATA_TYPE_ALIASES: dict[str, str] = {
    "character varying": "varchar",
    "character": "char",
    "double precision": "float8",
    "timestamp without time zone": "timestamp",
    "timestamp with time zone": "timestamptz",
}


@dataclass
class ColumnChange:
    """A single column-level change within a modified table."""

    name: str
    change_type: ColumnChangeType
    before: Column | None = None
    after: Column | None = None
    details: list[str] = field(default_factory=list)


@dataclass
class TableChange:
    """A table-level change and its nested schema object changes."""

    qualified_name: str
    change_type: TableChangeType
    column_changes: list[ColumnChange] = field(default_factory=list)
    fk_added: list[ForeignKey] = field(default_factory=list)
    fk_removed: list[ForeignKey] = field(default_factory=list)
    index_added: list[Index] = field(default_factory=list)
    index_removed: list[Index] = field(default_factory=list)


@dataclass
class SchemaDiff:
    """Structured diff between two named schema snapshots."""

    before_label: str
    after_label: str
    table_changes: list[TableChange] = field(default_factory=list)

    @property
    def has_changes(self) -> bool:
        return len(self.table_changes) > 0

    @property
    def summary(self) -> dict[str, int]:
        added = removed = modified = 0
        for tc in self.table_changes:
            if tc.change_type == "added":
                added += 1
            elif tc.change_type == "removed":
                removed += 1
            else:
                modified += 1
        return {"added": added, "removed": removed, "modified": modified}


def diff_schemas(before: Schema, after: Schema, before_label: str, after_label: str) -> SchemaDiff:
    """Compare two schemas and return structured diff."""
    before_map = {t.qualified_name: t for t in before.tables}
    after_map = {t.qualified_name: t for t in after.tables}
    all_names = sorted(set(before_map) | set(after_map))

    changes: list[TableChange] = []
    for name in all_names:
        b_table = before_map.get(name)
        a_table = after_map.get(name)

        if b_table is None and a_table is not None:
            changes.append(TableChange(qualified_name=name, change_type="added"))
        elif a_table is None and b_table is not None:
            changes.append(TableChange(qualified_name=name, change_type="removed"))
        elif b_table and a_table:
            table_change = _diff_table(b_table, a_table)
            if table_change:
                changes.append(table_change)

    return SchemaDiff(before_label=before_label, after_label=after_label, table_changes=changes)


def _diff_table(before: Table, after: Table) -> TableChange | None:
    col_changes = _diff_columns(before.columns, after.columns)
    fk_added, fk_removed = _diff_fks(before.foreign_keys, after.foreign_keys)
    idx_added, idx_removed = _diff_indexes(before.indexes, after.indexes)

    if not col_changes and not fk_added and not fk_removed and not idx_added and not idx_removed:
        return None

    return TableChange(
        qualified_name=before.qualified_name,
        change_type="modified",
        column_changes=col_changes,
        fk_added=fk_added,
        fk_removed=fk_removed,
        index_added=idx_added,
        index_removed=idx_removed,
    )


def _diff_columns(before: list[Column], after: list[Column]) -> list[ColumnChange]:
    before_map = {c.name: c for c in before}
    after_map = {c.name: c for c in after}
    changes: list[ColumnChange] = []

    for name in sorted(set(before_map) | set(after_map)):
        b_col = before_map.get(name)
        a_col = after_map.get(name)

        if b_col is None and a_col is not None:
            changes.append(ColumnChange(name=name, change_type="added", after=a_col))
        elif a_col is None and b_col is not None:
            changes.append(ColumnChange(name=name, change_type="removed", before=b_col))
        elif b_col and a_col:
            details = []
            if not _data_types_equivalent(b_col.data_type, a_col.data_type):
                details.append(f"type: {b_col.data_type} → {a_col.data_type}")
            if b_col.is_nullable != a_col.is_nullable:
                details.append(f"nullable: {b_col.is_nullable} → {a_col.is_nullable}")
            if not _defaults_equivalent(b_col.default, a_col.default):
                details.append(f"default: {b_col.default!r} → {a_col.default!r}")
            if b_col.is_primary_key != a_col.is_primary_key:
                details.append(f"primary key: {b_col.is_primary_key} → {a_col.is_primary_key}")
            if details:
                changes.append(
                    ColumnChange(
                        name=name,
                        change_type="modified",
                        before=b_col,
                        after=a_col,
                        details=details,
                    )
                )
    return changes


def _fk_key(fk: ForeignKey) -> ForeignKeyDiffKey:
    return (
        fk.name,
        tuple(fk.columns),
        fk.referenced_schema,
        fk.referenced_table,
        tuple(fk.referenced_columns),
    )


def _diff_fks(
    before: list[ForeignKey], after: list[ForeignKey]
) -> tuple[list[ForeignKey], list[ForeignKey]]:
    before_keys = {_fk_key(fk): fk for fk in before}
    after_keys = {_fk_key(fk): fk for fk in after}
    added = [after_keys[k] for k in after_keys if k not in before_keys]
    removed = [before_keys[k] for k in before_keys if k not in after_keys]
    return added, removed


def _idx_key(idx: Index) -> IndexDiffKey:
    return (idx.name, tuple(idx.columns), idx.is_unique, idx.method)


def _diff_indexes(before: list[Index], after: list[Index]) -> tuple[list[Index], list[Index]]:
    before_keys = {_idx_key(idx): idx for idx in before}
    after_keys = {_idx_key(idx): idx for idx in after}
    added = [after_keys[k] for k in after_keys if k not in before_keys]
    removed = [before_keys[k] for k in before_keys if k not in after_keys]
    return added, removed


def _normalize_data_type(data_type: str) -> str:
    """Map Postgres type spellings to a canonical form for comparison."""
    normalized = data_type.lower().strip()
    return _DATA_TYPE_ALIASES.get(normalized, normalized)


def _data_types_equivalent(before: str, after: str) -> bool:
    return _normalize_data_type(before) == _normalize_data_type(after)


def _normalize_default(default: str | None) -> str | None:
    """Normalize default expressions so equivalent Postgres forms compare equal."""
    if default is None:
        return None

    normalized = default.strip()
    if normalized.upper() == "NULL":
        return None
    if "::" in normalized:
        normalized = normalized.rsplit("::", 1)[0].strip()
    return normalized


def _defaults_equivalent(before: str | None, after: str | None) -> bool:
    return _normalize_default(before) == _normalize_default(after)


def format_diff_text(diff: SchemaDiff) -> str:
    """Render diff as plain text for CI output."""
    summary = diff.summary
    lines = [
        f"Schema diff: {diff.before_label} → {diff.after_label}",
        (
            f"Tables added: {summary['added']}, removed: {summary['removed']}, "
            f"modified: {summary['modified']}"
        ),
        "",
    ]
    for tc in diff.table_changes:
        if tc.change_type == "added":
            lines.append(f"+ TABLE {tc.qualified_name}")
        elif tc.change_type == "removed":
            lines.append(f"- TABLE {tc.qualified_name}")
        else:
            lines.append(f"~ TABLE {tc.qualified_name}")
            for cc in tc.column_changes:
                if cc.change_type == "added" and cc.after is not None:
                    lines.append(f"  + COLUMN {cc.name} ({cc.after.data_type})")
                elif cc.change_type == "removed" and cc.before is not None:
                    lines.append(f"  - COLUMN {cc.name} ({cc.before.data_type})")
                else:
                    lines.append(f"  ~ COLUMN {cc.name}: {', '.join(cc.details)}")
            for fk in tc.fk_added:
                lines.append(f"  + FK {fk.name} → {fk.referenced_schema}.{fk.referenced_table}")
            for fk in tc.fk_removed:
                lines.append(f"  - FK {fk.name} → {fk.referenced_schema}.{fk.referenced_table}")
            for idx in tc.index_added:
                lines.append(f"  + INDEX {idx.name} ({', '.join(idx.columns)})")
            for idx in tc.index_removed:
                lines.append(f"  - INDEX {idx.name} ({', '.join(idx.columns)})")
    return "\n".join(lines)
