# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Static website for the Contextual Dynamics Lab at Dartmouth College. Hosted on GitHub Pages at [context-lab.com](https://context-lab.com). Content pages (publications, people, software, news) are **auto-generated** from Excel spreadsheets via a Python build system — never edit the root HTML for those pages directly.

## Commands

```bash
# Install dependencies (Python >= 3.10; CI uses 3.11. The Google Calendar
# client prints an importlib.metadata error on 3.9)
uv venv --python 3.11 .venv && VIRTUAL_ENV=.venv uv pip install -r requirements-build.txt

# Validate spreadsheet data
cd scripts && python validate_data.py

# Build all content pages (publications, people, software, news)
cd scripts && python build.py

# Build CV (requires XeLaTeX + Dartmouth Ruzicka fonts)
cd scripts && python build_cv.py

# Run full test suite
python -m pytest tests/ -v

# Run a single test file
python -m pytest tests/test_build_publications.py -v

# Lint and type check (both gate build-content.yml; run from repo root)
ruff check          # config in ruff.toml
ruff check --fix    # apply the auto-fixable subset
mypy                # config in mypy.ini

# Dartmouth Chat is down until further notice (2026-12-08): the live tests in
# tests/test_dartmouth_chat.py skip (DARTMOUTH_CHAT_SKIPPED there is the
# switch) and bios use the local model. To check whether the service is back:
CDL_RUN_DARTMOUTH_TESTS=1 python -m pytest tests/test_dartmouth_chat.py -v

# Pre-push validation (lint + type check + validation + build + tests)
cd scripts && python pre_push_check.py

# Local dev server
python3 -m http.server 8000

# Add hand-drawn borders to people photos (people images only; publication
# thumbnails and news images are plain crops with no border)
python scripts/add_borders.py photo.jpg images/people/ --face

# Onboard new member (from scripts/ dir). The bio is edited by Qwen 3.8 on
# chat.dartmouth.edu, or by the same model on this machine when that service is
# down or no key is set (Ollama: `ollama pull qwen3.8:27b`; another server via
# CDL_LOCAL_LLM_URL / CDL_LOCAL_LLM_MODEL). --skip-llm keeps the bio as given.
# Safe to re-run: a second run with --teams adds a pending invitee to the teams.
python onboard_member.py "First Last" --rank "grad student" --photo headshot \
    --bio "..." --website URL --github username --teams "Stock Prophet" --gmail address

# Offboard member to alumni (from scripts/ dir). Updates people.xlsx, the CV
# source and the lab-manual, then rebuilds people.html and the CV
# (--skip-rebuild to batch several, then build once)
python offboard_member.py "member name" --end-year 2025

# Reconcile people across website, CV, and lab-manual
cd scripts && python reconcile_people.py --dry-run  # report only
cd scripts && python reconcile_people.py             # apply auto-fixes

# Initialize lab-manual submodule (required for reconciliation)
git submodule update --init
```

## Architecture

### Content Pipeline

```
data/*.xlsx  →  scripts/build_*.py  →  root *.html (auto-generated)
                    ↑
            templates/*.html (markers like <!-- PUBLICATIONS_PAPERS -->)
```

Each `build_*.py` follows the same pattern:
1. Load spreadsheet with `utils.load_spreadsheet_all_sheets()`
2. Generate HTML fragments
3. Inject into template via `utils.inject_content(template, output, {"MARKER": html})`

`software.html` gets one section per sheet of `data/software.xlsx`, in sheet order (`build_software.generate_sections`), with its icon at `images/software/<sheet>-icon.png`. Add a language by adding a sheet and icon, not by editing the template.

### People: three sources, one order

People appear in `data/people.xlsx`, `documents/JRM_CV.tex` and `lab-manual/lab_manual.tex`, and all three should agree on names, years and order. `build_people.py` orders the undergrad alumni on `people.html` by their order in the CV (`parse_cv_undergrad_order`), so the CV's order is the reference: start year newest first, then name. `scripts/people_order.py` holds that rule; onboarding and offboarding insert every CV, lab-manual and alumni-sheet entry at its sorted position through it. `reconcile_people.py` checks names only, not years or order.

### Key Directories

| Directory | Purpose |
|-|-|
| `data/` | Source spreadsheets (publications.xlsx, people.xlsx, software.xlsx, news.xlsx) + Dartmouth fonts |
| `templates/` | HTML templates with `<!-- MARKER -->` injection points |
| `scripts/` | Python build system, validation, onboarding/offboarding tools |
| `tests/` | pytest suite — conftest.py adds `scripts/` to sys.path |
| `documents/` | CV source (JRM_CV.tex) and generated outputs (PDF, HTML) |
| `css/style.css` | Single stylesheet with CSS variables at top |
| `js/main.js` | All JS components (9 init functions) |
| `lab-manual/` | Git submodule — [ContextLab/lab-manual](https://github.com/ContextLab/lab-manual) (init with `git submodule update --init`) |

### CV and website: one set of spreadsheets

The CV's publication list (papers + chapters tabs of `data/publications.xlsx`) and its software list (every tab of `data/software.xlsx`) are generated by `scripts/cv_sync.py`, between `% BEGIN GENERATED ...` / `% END GENERATED ...` markers in `documents/JRM_CV.tex`. Never edit inside the markers; edit the spreadsheet. `build.py` and `build_cv.py` both run the sync, and `tests/test_cv_sync.py` fails if the committed CV has drifted from the spreadsheets (`cd scripts && python cv_sync.py` fixes it). Both lists are newest first; items from the same year keep spreadsheet order. Citations are worded by `citation_utils.paper_venue_detail()` for both the website and the CV.

Trainee marks in the CV (underlined = undergrad, italic = grad, both = postdoc) come from each row's `author_roles` cell (`Jolly E: postdoc; Zhu Z: none`) if the author is named there, otherwise from `cv_sync.default_role()`: the most recent role the author had started by the item's year, per the CV's mentorship lists. Items from before someone joined stay unmarked. A `cv_note` cell adds CV-only text after a publication.

### CV Pipeline

`documents/JRM_CV.tex` → `scripts/build_cv.py` + `scripts/extract_cv.py` (custom LaTeX→HTML parser) → `documents/JRM_CV.pdf` + `documents/JRM_CV.html`

The PDF build is reproducible: `build_cv.py` runs xelatex with `SOURCE_DATE_EPOCH` set to JRM_CV.tex's last commit time (its modification time while it has uncommitted edits), so rebuilding unchanged source gives identical bytes and the CV's "Last updated" date is the date the source last changed. A different TeX installation (e.g. CI's Ubuntu TeX Live) can still produce different bytes, which is why CI commits its own PDF.

### GitHub Actions

- **build-content.yml**: Triggers on changes to `data/`, `templates/`, `scripts/`, `tests/`, `requirements-build.txt`, `ruff.toml`, or `mypy.ini`. Lints (`ruff check`), type checks (`mypy`), validates, builds, runs tests, auto-commits regenerated HTML and `JRM_CV.tex`. Lint and type check run *before* the build, so a script that fails them never generates a page.
- **build-cv.yml**: Triggers on changes to `documents/JRM_CV.tex`, `data/publications.xlsx`, `data/software.xlsx`, CV scripts, or `css/cv.css`. Regenerates the CV's spreadsheet-built lists, compiles LaTeX, runs tests, auto-commits the .tex, PDF and HTML.

## Critical Rules

- **Never edit auto-generated root HTML** (`publications.html`, `people.html`, `software.html`, `news.html`) — edit `data/*.xlsx` or `templates/*.html` instead
- **Never edit the generated CV outputs** (`documents/JRM_CV.html`, `documents/JRM_CV.pdf`) — both are built from `documents/JRM_CV.tex` by `scripts/build_cv.py`
- **Never edit the CV's generated blocks** (between `% BEGIN GENERATED` and `% END GENERATED` in `JRM_CV.tex`) — edit `data/publications.xlsx` or `data/software.xlsx`
- **Every generated file is produced by a build, never by hand.** After changing a source (`data/*.xlsx`, `templates/*.html`, `documents/JRM_CV.tex`), regenerate with `cd scripts && python build.py` and/or `python build_cv.py`, then commit the source *and* its regenerated output together. Any diff in a generated file must be reproducible by deleting it and re-running the build.
- **Never use `!important`** in CSS without explicit justification
- **Never add inline styles** to templates — use CSS classes
- **Always run tests before pushing**: `python -m pytest tests/ -v`
- **All headings are lowercase** via `text-transform: lowercase` in CSS

## Design System

- **Colors**: `--primary-green: rgb(0, 112, 60)`, `--bg-green: rgba(0, 112, 60, 0.2)`, `--dark-text: rgba(0, 0, 0, 0.7)`
- **Font**: Nunito Sans, 300 weight body, 14px base, 1.7 line-height
- **Images**: people photos are 500x500px with hand-drawn green borders (`scripts/add_borders.py --face`, face-detect cropping). Publication thumbnails (300x300px) and news images (500x500px) are plain center-crops with no border
- **Forms**: Formspree backend — endpoint in form `action` attribute
