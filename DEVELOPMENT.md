# Development Guide (`DEVELOPMENT.md`)

> **Keep this guide current.** If a pull request introduces significant architectural, tooling, or workflow changes, please update `DEVELOPMENT.md` (and [AGENTS.md](AGENTS.md)) in the same PR.

Welcome to **`catholic-readings-vietnamese-api` (CRVA)** — a free static JSON REST API and landing page for daily Vietnamese Catholic Mass readings aligned with the USCCB liturgical calendar. It is built with Python 3.12 (`requests`, `beautifulsoup4`), `pytest`, `ruff`, vanilla HTML/CSS/JS, and GitHub Actions/Pages.

---

## Prerequisites & Local Setup

- **Python 3.12**
- **Dependencies** (pinned in `requirements.txt`): `requests`, `beautifulsoup4`, `pytest`, and `ruff`.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Repository Overview

- `src/` — Python scraper, year-generation scripts, liturgical override rules, schema validator, and `pytest` unit tests.
- `mappings/` — The 73-book biblical crosswalk mapping between USCCB, `ktcgkpv`, and `thanhlinh` conventions.
- `readings/` — Generated static daily JSON endpoints (`{YYYY}/{MM-DD}.json`) and the coverage manifest (`index.json`), including citations and `\n`-delimited full reading/psalm/acclamation/gospel texts (`firstReadingText`, `secondReadingText`, `gospelText`, plus `thirdReadingText`–`seventhReadingText` and `epistleText` under `additionalReadings`).
- `static/` & `index.html` — Static GitHub Pages landing page and interactive date-picker UI (supporting collapsible full reading texts, `additionalReadings`, and `additionalMasses`).
- `.github/workflows/` — GitHub Actions CI checks and scheduled reading sync workflows.

### Key Paths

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

---

## Common Commands

The `Makefile` provides shortcuts for local development (matching the checks run in CI):

```bash
# Check formatting (ruff, line length 120)
make fmt-check

# Auto-format Python files
make fmt

# Run linter checks (ruff rules: F, W, I on src/**/*.py)
make lint-check

# Auto-fix lint issues
make lint

# Run unit tests
make test
# Or run the full pytest suite directly (same as CI):
PYTHONPATH=. pytest -v

# Validate generated readings schema & data integrity
make validate

# Download local CI/release tools (.bin/gitversion)
make tools

# Bump semantic version tag locally (run automatically in CI on merge to main)
make promote

# Remove local .venv and .bin/
make clean
```

---

## Coding Conventions

- **Dependency & Feature Tracking:** Track features sequentially using `CRVA-####` identifiers and keep all dependencies pinned (`==`) in `requirements.txt`.
- **Formatting & Linting (`ruff`):**
  - Line length `120`, double quotes, LF line endings, 4-space indentation (`pyproject.toml`).
  - Lint rules `F`, `W`, and `I` enforced on `src/**/*.py`.
- **File Naming:**
  - Python modules and tests: `snake_case.py` (prefix test files with `test_`).
  - Static web assets and feature branches: `kebab-case`.
  - Daily reading JSON files: `readings/{YYYY}/{MM-DD}.json`.
- **Python Best Practices:**
  - Use `<obj> is not None` / `<obj> is None` instead of `!= None` / `== None`.
  - Prefer explicit conditional checks over ambiguous truthy checks where clarity matters.
  - Avoid `Any` type annotations wherever concrete types can be used.
- **Generated & Mapping Data:**
  - Avoid hand-editing generated files under `readings/`—regenerate them via the Python scripts or sync workflows.
  - Preserve existing crosswalks in `mappings/bible_books.json` and rules in `src/overrides.json` unless your task specifically updates liturgical mappings.

---

## Git & Pull Request Workflow

1. **Create a Feature Branch** — Never push directly to `main`. Name your branch using the `CRVA` sequence:
   ```
   catholic-readings-vietnamese-api-####
   ```
   *(Example: `catholic-readings-vietnamese-api-0006-short-description`)*

2. **Verify Before Opening a PR:**
   - Run `make fmt-check` and `make lint-check`.
   - Run `PYTHONPATH=. pytest -v` (or `make test`) and `PYTHONPATH=. python src/validate.py`.
   - For `static/` UI changes, verify the page locally and include screenshots or manual verification notes in the PR.

3. **PR Title & Description:**
   - **Title:** `[CRVA-####] <feature title>`
   - **Description:** Briefly summarize all tasks completed in the PR.

4. **CI & Review:**
   - Ensure all GitHub CI checks pass and obtain a PR approval before merging into `main`.
