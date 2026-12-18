# AGENTS.md

> **Keep this file current.** If any future MR introduces a large architectural, structural, tooling, or workflow change, update this `AGENTS.md` file within that same MR to reflect those relevant changes.

AI Agent Context for `catholic-readings-vietnamese-api` (CRVA) — a free static JSON REST API and landing page for daily Vietnamese Catholic Mass readings aligned with the USCCB liturgical calendar, built with Python 3.12 (`requests`, `beautifulsoup4`), `pytest`, `ruff`, vanilla HTML/CSS/JS, and GitHub Actions/Pages.

## Context

`catholic-readings-vietnamese-api` generates and serves static daily JSON reading files over GitHub Pages:

- `src/` contains the Python scraping, year-generation, liturgical override, validation, and unit-test code.
- `mappings/` holds the 73-book biblical crosswalk mapping between USCCB, `ktcgkpv`, and `thanhlinh` conventions.
- `readings/` stores the generated static JSON endpoints organized by year (`{YYYY}/{MM-DD}.json`) along with a coverage manifest (`index.json`). Each daily reading payload includes citations plus `\n`-delimited full text fields (`firstReadingText`, `secondReadingText`, `psalmText`, `gospelAcclamationText`, `gospelText`, and `additionalReadings` fields `thirdReadingText`–`seventhReadingText`, `epistleText`, and `secondPsalmText`–`seventhPsalmText` on multi-reading days like the Easter Vigil).
- `static/` and root `index.html` provide the static landing page and interactive date-picker UI for querying the API (including collapsible reading texts, `additionalReadings`, and `additionalMasses`).
- `.github/workflows/` defines CI checks and scheduled reading synchronization jobs.

## Key Paths

| Path | Purpose |
|------|---------|
| `README.md` | Project overview, API endpoints, and contributor details |
| `GITHUB_PAGES_SETUP.md` | GitHub Pages deployment and hosting setup guide |
| `pyproject.toml` | `ruff` formatting/linting and `pytest` configuration |
| `Makefile` | Local shortcuts for formatting, linting, testing, validation, promotion, and cleanup |
| `Makefile.tools` | Downloads `.bin/gitversion` for automated semantic version tagging |
| `requirements.txt` | Pinned Python runtime and dev dependencies |
| `index.html` | Root entry point for the GitHub Pages landing page |
| `static/front-page.html` | Landing page HTML template |
| `static/app.js` | Frontend logic and dynamic date-picker behavior |
| `static/styles.css` | Landing page styling |
| `src/scraper.py` | Core scraper, `ReadingSlot` schema ordering, reading-text parser, and USCCB-aligned matcher |
| `src/validate.py` | Schema, nesting, encoding, and reading-text validator for generated readings |
| `src/overrides.json` | Manual liturgical/date override rules |
| `src/generate_*_readings.py` | Per-year reading generation entry points |
| `src/tests/` | Unit tests (`pytest`) and test fixtures |
| `mappings/bible_books.json` | 73-book crosswalk mapping (`USCCB`, `ktcgkpv`, `thanhlinh`) |
| `readings/index.json` | Coverage manifest of available reading dates |
| `readings/{YYYY}/{MM-DD}.json` | Static daily Mass reading JSON endpoints |
| `.github/workflows/ci.yml` | CI & release pipeline (PR format/lint/tests/validation; `main` format/lint, change detection, and tag/release promotion) |
| `.github/workflows/update-readings.yml` | Scheduled workflow to sync upcoming readings |

## Coding Conventions

- **Version Tagging:** Track features sequentially using `CRVA-####` identifiers and keep dependencies pinned (`==`) in `requirements.txt`. Semantic release tags (`v*`) are managed via `.bin/gitversion` (`make promote`) on post-merge pushes to `main` when releasable files change.
- **Formatting & Linting (`ruff`):**
  - Line length: `120`, double quotes, LF line endings, 4-space indentation (`pyproject.toml`).
  - Lint rules: `F`, `W`, `I` on `src/**/*.py`.
  - Run `make fmt-check` (`ruff format --line-length=120 --no-cache --check`) and `make lint-check` (`ruff check`), or auto-fix with `make fmt` and `make lint`.
- **File Naming:**
  - Python modules and tests: `snake_case.py` (tests prefixed with `test_`).
  - Static web assets and feature branches: `kebab-case`.
  - Daily reading JSON files: `readings/{YYYY}/{MM-DD}.json`.
- **MR Expectations:**
  - Follow all `ruff` formatting and linting conventions.
  - Follow Python best practices: use `<obj> is not None` / `<obj> is None` instead of `!= None` / `== None`, avoid ambiguous truthy conditional checks where explicit checks are clearer, and avoid `Any` type annotations wherever concrete types can be used.
  - Verify functionality before opening an MR: run `PYTHONPATH=. pytest -v` (or `make test`) and `PYTHONPATH=. python src/validate.py`, and include screenshots or manual verification notes for `static/` UI changes when applicable.
  - Always work on a feature branch (never push directly to `main`).
  - Ensure all branch checks pass and obtain an MR approval before merging into `main`.

## AI-Specific Guidance

- Run `make fmt-check`, `make lint-check`, `PYTHONPATH=. pytest -v`, and `PYTHONPATH=. python src/validate.py` after modifying Python code in `src/`.
- Do not hand-edit generated files under `readings/` unless regenerating them through the Python scripts or intentional sync workflows.
- Preserve existing crosswalks in `mappings/bible_books.json` and rules in `src/overrides.json` unless the task explicitly calls for liturgical mapping updates.
- Keep `AGENTS.md` updated whenever new top-level directories, scripts, or workflows are added.

## Commit & MR Conventions

- **Branch Naming:** `catholic-readings-vietnamese-api-####` (e.g., `catholic-readings-vietnamese-api-0006-short-description`)
- **MR Title:** `"[CRVA-####] <feature title>"`
- **MR Description:** Briefly describe all tasks completed in that MR.
- **CI:** GitHub CI runs `fmt-check`, `lint-check`, and `unit-test` (including `make validate`) on pull requests targeting `main`, and runs `fmt-check`, `lint-check`, `detect-changes`, and conditional `promote` (version tag + GitHub Release) on post-merge pushes to `main`.
