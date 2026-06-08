# Idea Selection

**Date:** 2026-06-08  
**Profile:** Solo MVP builder, open to any strong open-source idea

## Selected candidates

| Rank | Idea | One-line pitch | Why selected |
|------|------|----------------|--------------|
| **1 (Primary)** | **Live Schema Docs** | Your database diagram that never lies | Best balance of validated dev pain, visual demo-ability, and shippable Postgres-only scope |
| **2 (Backup)** | **Offline Memex** | Save the web, search it forever, export anytime | Recurring HN demand, highly dogfoodable, but crowded (Karakeep, Linklore, Hoarder) |

## Decision

**Build SchemaLive (Live Schema Docs) as the MVP.**

Rationale:
- Clear single workflow: connect Postgres → generate ERD → snapshot → diff after migration
- Visual output developers share in READMEs and PRs
- Postgres-only keeps scope tight for a 2-week solo build
- Competitors (Atlas, pgModeler, pgdesigner) are powerful but heavy; gap exists for a zero-config CLI that outputs beautiful standalone HTML
- Offline Memex remains the backup if SchemaLive feedback is weak

## Non-goals for v1

- Multi-database support (MySQL, SQLite)
- GUI desktop app
- Migration generation (Atlas/pg-schema-diff own this)
- Cloud hosting or accounts
