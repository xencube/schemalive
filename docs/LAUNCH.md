# SchemaLive launch kit

Prepared launch materials for Show HN and r/PostgreSQL (or r/selfhosted).

## Pre-launch checklist

- [x] README with 30-second install
- [x] Demo Postgres + sample schema
- [x] CI passing
- [x] CONTRIBUTING.md with good first issues
- [ ] Record 30-second demo GIF (see commands below)
- [ ] Push to GitHub and update README URLs
- [ ] Post Show HN
- [ ] Post r/PostgreSQL

## Demo GIF recording commands

```bash
# Terminal 1: start demo DB
docker compose up demo-db -d

# Terminal 2: run demo workflow
export DATABASE_URL="postgresql://demo:demo@localhost:5433/bookstore"
schemalive inspect -o schema.html
schemalive snapshot save v1
psql "$DATABASE_URL" -f demo/migration_v2.sql
schemalive snapshot save v2
schemalive snapshot diff v1 v2 -o changes.html
open schema.html changes.html
```

Record with QuickTime / OBS / asciinema. Save as `docs/images/demo.gif` and add to README.

---

## Show HN post

**Title:** Show HN: SchemaLive – Postgres ERD that stays current, with migration diff

**Body:**

I built SchemaLive because our team's schema diagrams in Confluence were always wrong after migrations. pgAdmin's ERD isn't shareable, and Atlas/pgModeler felt heavy for "just show me what changed."

SchemaLive is a CLI that:
- Connects to Postgres and generates a standalone HTML ERD (Mermaid + table details)
- Saves schema snapshots as JSON
- Diffs two snapshots into a visual change report for PR review

```bash
pip install schemalive
schemalive inspect --url "$DATABASE_URL" -o schema.html
schemalive snapshot save before
# run migration
schemalive snapshot save after
schemalive snapshot diff before after -o changes.html
```

MIT licensed, Postgres-only for v1. Would love feedback on whether CI integration or MySQL should come next.

GitHub: https://github.com/schemalive/schemalive

---

## Reddit post (r/PostgreSQL)

**Title:** [Tool] SchemaLive – open-source CLI for Postgres ERD + schema diff snapshots

**Body:**

Hey r/PostgreSQL — I open-sourced a small CLI called SchemaLive.

**Problem:** ERD diagrams go stale immediately after migrations. Existing tools are either heavy (pgModeler, Atlas) or not shareable (pgAdmin).

**What it does:**
1. `schemalive inspect` → interactive HTML ERD you can commit to your repo
2. `schemalive snapshot save/diff` → visual before/after for migration PRs

Docker demo included. MIT license.

Link: https://github.com/schemalive/schemalive

Happy to answer questions or take feature requests. What's the one thing you wish schema docs did that they don't today?

---

## Initial GitHub issues (create after push)

### Issue 1: GitHub Action for PR schema diff comments
**Labels:** `good first issue`, `enhancement`, `ci`

Add a GitHub Action that runs `schemalive snapshot diff` on PRs when migration files change and posts a summary comment.

### Issue 2: `--exclude` table glob filter
**Labels:** `good first issue`, `enhancement`

Mirror `--include` with `--exclude` for large databases.

### Issue 3: PNG/SVG export for README embedding
**Labels:** `enhancement`

Export ERD as static image without browser.

### Issue 4: MySQL support
**Labels:** `enhancement`, `help wanted`

Extend introspection beyond Postgres.

---

## Feedback iteration plan

After launch, watch for:
1. **First 5 GitHub issues** — if 3+ ask for the same thing, prioritize it
2. **Show HN comments** — note objections (competition, missing features)
3. **Star/fork ratio** — forks mean people are building on it

Kill criteria (pivot to Offline Memex backup idea):
- <10 stars after 2 weeks with active promotion
- Feedback consistently says "just use Atlas"
