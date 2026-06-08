"""Schema snapshot persistence."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict
from urllib.parse import urlsplit, urlunsplit

from schemalive.introspect import Schema

DEFAULT_SNAPSHOT_DIR = Path(".schemalive/snapshots")
SNAPSHOT_FORMAT_VERSION = 1


class SnapshotInfo(TypedDict):
    """Metadata shown by the snapshot list command."""

    name: str
    created_at: str | None
    tables: int
    path: str


@dataclass(frozen=True)
class SnapshotRecord:
    """Fully typed snapshot loaded from disk."""

    name: str
    created_at: str
    schema: Schema
    source_url: str | None = None
    format_version: int = SNAPSHOT_FORMAT_VERSION


def snapshot_dir(base: Path | None = None) -> Path:
    """Return the directory where snapshots are stored."""
    return base or DEFAULT_SNAPSHOT_DIR


def save_snapshot(
    name: str,
    schema: Schema,
    *,
    url: str | None = None,
    base_dir: Path | None = None,
) -> Path:
    """Save a schema snapshot to disk."""
    directory = snapshot_dir(base_dir)
    directory.mkdir(parents=True, exist_ok=True)

    path = _snapshot_path(name, base_dir)
    payload = {
        "format_version": SNAPSHOT_FORMAT_VERSION,
        "name": name,
        "created_at": datetime.now(UTC).isoformat(),
        "source_url": _redact_url(url) if url else None,
        "schema": schema.to_dict(),
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def load_snapshot(name: str, base_dir: Path | None = None) -> SnapshotRecord:
    """Load a schema snapshot by name."""
    path = _snapshot_path(name, base_dir)
    if not path.exists():
        raise FileNotFoundError(f"Snapshot not found: {name} (looked in {path})")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Snapshot file is not valid JSON: {path}") from exc

    schema_payload = data.get("schema")
    if not isinstance(schema_payload, dict):
        raise ValueError(f"Snapshot file is missing schema data: {path}")

    return _parse_snapshot_payload(data, fallback_name=path.stem)


def list_snapshots(base_dir: Path | None = None) -> list[SnapshotInfo]:
    """List all saved snapshots with metadata."""
    directory = snapshot_dir(base_dir)
    if not directory.exists():
        return []

    snapshots: list[SnapshotInfo] = []
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        snapshots.append(
            {
                "name": path.stem,
                "created_at": data.get("created_at"),
                "tables": len(data.get("schema", {}).get("tables", [])),
                "path": str(path),
            }
        )
    return snapshots


def _snapshot_path(name: str, base_dir: Path | None = None) -> Path:
    """Build a safe snapshot file path from a user-provided name."""
    safe_name = _validate_snapshot_name(name)
    return snapshot_dir(base_dir) / f"{safe_name}.json"


def _validate_snapshot_name(name: str) -> str:
    """Reject empty names or names that try to escape the snapshot directory."""
    normalized = name.replace("\\", "/")
    if not normalized.strip() or "/" in normalized or normalized in {".", ".."}:
        raise ValueError("Invalid snapshot name. Use a simple name without path separators.")
    return name


def _redact_url(url: str) -> str:
    """Remove password from database URL for storage."""
    parsed = urlsplit(url)
    if not parsed.scheme or not parsed.netloc or "@" not in parsed.netloc:
        return url

    userinfo, hostinfo = parsed.netloc.rsplit("@", 1)
    if ":" not in userinfo:
        return url

    username = userinfo.split(":", 1)[0]
    netloc = f"{username}:***@{hostinfo}"
    return urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))


def _parse_snapshot_payload(data: dict[str, Any], *, fallback_name: str) -> SnapshotRecord:
    """Parse a snapshot JSON payload into a SnapshotRecord."""
    schema_payload = data.get("schema")
    if not isinstance(schema_payload, dict):
        raise ValueError("Snapshot file is missing schema data")

    return SnapshotRecord(
        name=str(data.get("name", fallback_name)),
        created_at=str(data.get("created_at", "")),
        schema=Schema.from_dict(schema_payload),
        source_url=data.get("source_url"),
        format_version=int(data.get("format_version", 1)),
    )
