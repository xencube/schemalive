# SchemaLive

**Your PostgreSQL schema diagram that never lies.**

SchemaLive connects to a Postgres database, generates a beautiful standalone HTML ERD, saves schema snapshots, and shows exactly what changed between migrations — in one CLI command.

```bash
pip install schemalive
schemalive inspect --url "$DATABASE_URL" -o schema.html
schemalive snapshot save before_migration
# ... run migration ...
schemalive snapshot save after_migration
schemalive snapshot diff before_migration after_migration -o changes.html
```

![SchemaLive ERD example](docs/images/erd-preview.svg)

See a full interactive example in [`docs/examples/schema.html`](docs/examples/schema.html) and migration diff in [`docs/examples/changes.html`](docs/examples/changes.html).

## Problem

Database schema diagrams in draw.io or Confluence are stale the day after a migration. Tools like pgAdmin generate ERDs but they aren't shareable, diffable, or commit-friendly. Atlas and pgModeler are powerful but heavy for the simple ask: *"Show me my schema and what changed."*

## Solution (MVP — one workflow)

1. **Inspect** — Connect to Postgres → interactive HTML ERD
2. **Snapshot** — Save schema state as JSON (version-control friendly)
3. **Diff** — Compare two snapshots → visual change report for PR review

## 30-second install

```bash
# Install
pip install schemalive

# Or run without installing
pipx run schemalive inspect --url "postgresql://user:pass@localhost:5432/mydb" -o schema.html

# Docker (includes demo Postgres)
docker compose up demo
schemalive inspect --url "postgresql://demo:demo@localhost:5433/bookstore" -o schema.html
open schema.html
```

## Usage

### Generate ERD

```bash
export DATABASE_URL="postgresql://user:pass@localhost:5432/mydb"

# Full database
schemalive inspect -o docs/schema.html

# Single schema
schemalive inspect --schema public -o public.html

# Filter tables (glob)
schemalive inspect --include "user*" --include "order*" -o subset.html
```

### Snapshots & diff

```bash
# Save before migration
schemalive snapshot save v1 --url "$DATABASE_URL"

# Run your migration (Alembic, Flyway, raw SQL, etc.)
psql "$DATABASE_URL" -f migrations/002_add_reviews.sql

# Save after & diff
schemalive snapshot save v2 --url "$DATABASE_URL"
schemalive snapshot diff v1 v2 -o migration-review.html
```

### CI integration

```bash
# Fail if schema changed unexpectedly (optional strict mode)
schemalive snapshot diff v1 v2 --format text
```

## MVP feature list

| Feature | Status |
|---------|--------|
| Postgres introspection (tables, columns, PK, FK, indexes) | ✅ |
| Interactive HTML ERD (Mermaid + table details) | ✅ |
| Schema snapshots (JSON) | ✅ |
| Snapshot diff with HTML report | ✅ |
| `--schema` and `--include` filters | ✅ |
| Docker Compose demo database | ✅ |

## Non-goals (v1)

- MySQL, SQLite, or other databases
- Migration SQL generation (use Atlas or pg-schema-diff)
- Desktop GUI
- Cloud hosting or user accounts
- Real-time schema watching / webhooks

## Roadmap

- [ ] GitHub Action for PR schema diff comments
- [ ] MySQL support
- [ ] Prisma schema import/compare
- [ ] PNG/SVG export for README embedding

## Development

```bash
git clone https://github.com/yourusername/schemalive.git
cd schemalive
pip install -e ".[dev]"
pytest
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Good first issues are labeled in GitHub.

## License

MIT — see [LICENSE](LICENSE).
