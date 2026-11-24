# PROGRESS

Tracks phase-by-phase status so a new session can resume. Spec: `docs/spec.md` (section 15 overrides 1–14).

## Phase plan

| # | Phase | Status |
|---|-------|--------|
| 0 | Repo setup: git, `.gitignore`, `.venv` (Python 3.12), dependencies, config, PROGRESS.md | done |
| 1 | Data profiling of `data/raw/*.csv`; confirm known issues; write profiling report | done |
| 2 | Database `agmarknet_dw`: schemas (raw, staging, dw, analytics, audit), DDL, star schema | pending |
| 3 | ETL pipeline: extract → staging → clean → standardise → dims → fact → RI checks → run stats; incremental + idempotent | pending |
| 4 | Market alias mapping `data/reference/market_aliases.csv` + commodity standardisation + unit classification | done (generated; pipeline integration in phase 3) |
| 5 | Data quality framework + generated report in `results/` | pending |
| 6 | Analytical SQL (≥15 queries) + reusable views | pending |
| 7 | Streamlit dashboard (5 pages) | pending |
| 8 | Power BI CSV export script + `docs/POWER_BI_SETUP.md` | pending |
| 9 | Pytest suite (uses temporary test database) | pending |
| 10 | Documentation set (docs/*.md, README) | pending |
| 11 | Final full run, tests, safety check, private GitHub repo + push | pending |

## Log
- Phase 0 done: git initialised (branch `main`), `.venv` with Python 3.12.16, deps pinned in `requirements.txt`, package `src/agmarknet_dw` (editable install), `.env` (git-ignored) + `.env.example`.
- Phase 1 + 4 done: `scripts/profile_raw.py` -> `results/data_profile.md`; `scripts/build_reference.py` -> `data/reference/{market_aliases,commodity_reference,grade_reference}.csv`.
  Findings: 148,493 rows; 0 bad dates; 171 raw market names -> 73 after whitespace/APMC normalisation; 19 codes with 2-3 spellings;
  8 grades; 4,076 exact duplicates only after market normalisation (renaming windows); 420 conflicting groups; 29 alias rows flagged
  needs_review (left unmerged; evidence of identical same-day prices recorded in notes); 7 livestock codes Rs/head, 15 unverified-unit codes.
