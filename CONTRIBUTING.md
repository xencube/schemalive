# Contributing to SchemaLive

Thank you for your interest in contributing! SchemaLive is a solo-MVP-turned-community project — every PR helps.

## Getting started

```bash
git clone https://github.com/schemalive/schemalive.git
cd schemalive
pip install -e ".[dev]"
docker compose up demo-db -d
pytest
```

## Development workflow

1. Fork the repo and create a branch (`feat/my-feature`)
2. Make your changes with tests
3. Run `pytest` and `ruff check schemalive tests`
4. Open a PR with a clear description and screenshot if UI-related

## Good first issues

Look for issues labeled `good first issue`:

- Add `--exclude` table glob filter
- Export ERD as PNG via headless browser
- GitHub Action for PR schema diff comments
- MySQL introspection (stretch)

## Code style

- Python 3.11+
- Type hints on public functions
- Keep the CLI simple — one job per command
- No unnecessary abstractions

## Reporting bugs

Include:
- SchemaLive version (`schemalive --version`)
- PostgreSQL version
- Command you ran
- Expected vs actual behavior

## Community

- Be friendly and constructive in reviews
- Respond to issues within 48 hours when possible
- Credit contributors in release notes
