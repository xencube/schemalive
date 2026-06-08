# Good first issues for new contributors

## 1. Add `--exclude` table glob filter

**Difficulty:** Easy  
**Labels:** `good first issue`, `enhancement`

Mirror the existing `--include` flag with `--exclude` so users can skip tables on large databases.

```bash
schemalive inspect --exclude "audit_*" --exclude "temp_*"
```

Files: `schemalive/introspect.py`, `schemalive/cli.py`, add tests.

---

## 2. GitHub Action for PR schema diff comments

**Difficulty:** Medium  
**Labels:** `good first issue`, `enhancement`, `ci`

Create `.github/workflows/schema-diff.yml` that:
1. Runs on PRs touching `migrations/` or `*.sql`
2. Saves before/after snapshots
3. Posts diff summary as PR comment

---

## 3. Read snapshot from file path

**Difficulty:** Easy  
**Labels:** `good first issue`

Allow `schemalive snapshot diff path/to/a.json path/to/b.json` for CI artifacts.

---

## 4. Environment variable for snapshot directory

**Difficulty:** Easy  
**Labels:** `good first issue`

Support `SCHEMALIVE_SNAPSHOT_DIR` to override `.schemalive/snapshots`.
