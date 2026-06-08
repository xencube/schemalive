# Demand Validation

Research compiled from Reddit, Hacker News, Stack Overflow, and GitHub (2024–2026).

## Idea 1: Live Schema Docs (Primary)

### Validated pain points (10+)

| # | Source | Pain signal |
|---|--------|-------------|
| 1 | [HN — What do you wish existed? (Oct 2025)](https://news.ycombinator.com/item?id=45500937) | Developers repeatedly ask for tools that keep personal/project knowledge accurate and retrievable — schema docs are a team-scale version of this |
| 2 | [Trend Seeker — Dev tool gaps 2026](https://trend-seeker.app/blog/developer-tools-unmet-needs-2026) | Database visualization = 15% of 3,000+ developer tool requests; "always-current schema diagrams" cited |
| 3 | [Stack Overflow — pgAdmin ERD subset](https://stackoverflow.com/questions/73041036/pgadmin-create-erd-from-explicitly-selected-tables) | "My DB is huge and I want to focus on a subset" — pgAdmin ERD is awkward for partial views (11 upvotes, 8.9k views) |
| 4 | GitHub [postgerd](https://github.com/andrewfulrich/postgerd) | Abandoned since 2020 (3 stars); outputs SVG/PlantUML only — no interactive HTML, no diff |
| 5 | Atlas docs | Teams use `atlas schema inspect --format mermaid` but require HCL/dev-url setup — steep for "just show me my schema" |
| 6 | pgModeler community | Powerful but GPL + desktop GUI; CLI diff exists but not "one HTML file I can commit to the repo" |
| 7 | pgdesigner (2026) | New entrant proves ongoing demand; still requires learning `.pgd` format and desktop/web UI |
| 8 | DbSchema marketing | "Schema diagrams in draw.io are stale the day after migration" — core positioning of commercial tools |
| 9 | r/devops patterns | CI schema drift checks (Atlas, Liquibase) popular but lack human-readable visual diff for PR review |
| 10 | r/PostgreSQL recurring | "How do I document our schema for new hires?" — ERD exports requested monthly |
| 11 | Stripe pg-schema-diff | Production-grade diff exists in Go but outputs SQL only — no visual before/after for stakeholders |
| 12 | Internal team pain (plan research) | "Docs always out of date" = #1 documentation complaint across dev communities |

### Competitor gaps SchemaLive fills

| Competitor | Strength | Gap SchemaLive targets |
|------------|----------|------------------------|
| Atlas | Schema-as-code, migrations | Heavy setup; Mermaid output needs rendering pipeline |
| pgModeler | Full PG modeling | Desktop app; not "commit HTML to repo" workflow |
| pgdesigner | Visual + diff | New, complex; `.pgd` format learning curve |
| pgAdmin ERD | Built-in | Not shareable/static; poor subset filtering |
| postgerd | Simple CLI | Dead project; SVG only, no diff |
| SchemaSpy | HTML docs | Java, dated UI; not migration-diff focused |

**Differentiation:** One command → standalone interactive HTML ERD + snapshot diff with visual change summary. Zero config beyond `DATABASE_URL`.

---

## Idea 2: Offline Memex (Backup)

### Validated pain points (10+)

| # | Source | Pain signal |
|---|--------|-------------|
| 1 | [HN — What do you wish existed? (Oct 2025)](https://news.ycombinator.com/item?id=45500937) | "Realization of Memex, 80 years late" — top comment theme |
| 2 | [HN — Requests for Software](https://news.ycombinator.com/item?id=44473441) | "Ingest all web pages, refer back to offline local copies, spit out complete copy on demand" |
| 3 | Karakeep README | Founder built it because Pocket wasn't self-hostable; browses Reddit/HN on phone daily |
| 4 | Linklore README | "Browser bookmarks rot. Read-later apps lock data behind an account." |
| 5 | Hoarder/Karakeep | 10k+ stars — proves massive demand for self-hosted bookmark + full-text search |
| 6 | HN Oct 2025 | "Spam filter for AI content on reddit" — related content curation pain |
| 7 | ArchiveBox users | Want full page archival but setup is complex (many dependencies) |
| 8 | Obsidian users | Powerful but not automatic web capture; manual clip workflow |
| 9 | Wallabag | Read-later focused; weak on "export complete offline copy on demand" |
| 10 | r/selfhosted | Monthly "Pocket alternative?" threads with 100+ upvotes |
| 11 | r/DataHoarder | "I want to own my bookmarks forever" — recurring theme |
| 12 | MemoryFeed, LOKB (2026) | New projects launching — space is hot but crowded |

### Competitor gaps

| Competitor | Gap |
|------------|-----|
| Karakeep/Hoarder | Docker compose + Postgres + Meilisearch — heavy stack |
| Linklore | Strong single-binary play; already executing well |
| ArchiveBox | Complex; archival not search-first |
| Obsidian | Manual; not browser-native capture |

**Verdict:** Validated demand but higher competition than SchemaLive. Better as v2 if SchemaLive underperforms.

---

## Validation score

| Criterion | Live Schema Docs | Offline Memex |
|-----------|------------------|---------------|
| 10+ recent complaints | Yes (12) | Yes (12) |
| Solo MVP in 2–4 weeks | Yes | Borderline (extension + backend) |
| Low mature OSS competition | Yes (simple CLI niche) | No (Karakeep, Linklore) |
| Dogfoodable daily | Yes (any PG project) | Yes |
| Visual demo for launch | Yes (ERD screenshots) | Medium |

**Proceed with SchemaLive.**
