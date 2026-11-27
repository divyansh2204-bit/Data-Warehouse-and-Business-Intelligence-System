# PROGRESS

Tracks phase-by-phase status so a new session can resume. Spec: `docs/spec.md` (section 15 overrides 1–14).

## Phase plan

| # | Phase | Status |
|---|-------|--------|
| 0 | Repo setup: git, `.gitignore`, `.venv` (Python 3.12), dependencies, config, PROGRESS.md | done |
| 1 | Data profiling of `data/raw/*.csv`; confirm known issues; write profiling report | done |
| 2 | Database `agmarknet_dw`: schemas (raw, ref, staging, dw, analytics, audit), DDL, star schema | done |
| 3 | ETL pipeline: extract → staging → clean → standardise → dims → fact → RI checks → run stats; incremental + idempotent | done |
| 4 | Market alias mapping `data/reference/market_aliases.csv` + commodity standardisation + unit classification | done (generated; pipeline integration in phase 3) |
| 5 | Data quality framework + generated report in `results/` | done |
| 6 | Analytical SQL (≥15 queries) + reusable views | done |
| 7 | Streamlit dashboard (5 pages) | done |
| 8 | Power BI CSV export script + `docs/POWER_BI_SETUP.md` | done |
| 9 | Pytest suite (uses temporary test database) | done |
| 10 | Documentation set (docs/*.md, README) | done |
| 11 | Final full run, tests, safety check, private GitHub repo + push | done |

## Log
- Phase 0 done: git initialised (branch `main`), `.venv` with Python 3.12.16, deps pinned in `requirements.txt`, package `src/agmarknet_dw` (editable install), `.env` (git-ignored) + `.env.example`.
- Phase 1 + 4 done: `scripts/profile_raw.py` -> `results/data_profile.md`; `scripts/build_reference.py` -> `data/reference/{market_aliases,commodity_reference,grade_reference}.csv`.
  Findings: 148,493 rows; 0 bad dates; 171 raw market names -> 73 after whitespace/APMC normalisation; 19 codes with 2-3 spellings;
  8 grades; 4,076 exact duplicates only after market normalisation (renaming windows); 420 conflicting groups; 29 alias rows flagged
  needs_review (left unmerged; evidence of identical same-day prices recorded in notes); 7 livestock codes Rs/head, 15 unverified-unit codes.
- Phase 2 + 3 done: `sql/ddl/01-05`, `scripts/init_db.py`, `scripts/run_pipeline.py [--rebuild]`, modules `extract/cleaning/transform/loaders/pipeline`.
  Run 1: 148,493 raw -> 17 quarantined, 4,076 exact dups, 420 conflicts discarded (840 conflict rows logged), 143,980 fact rows; RI all 0.
  Re-run = `no_new_data` (files skipped by SHA-256); `--rebuild` reproduces 143,980 rows.
- Phase 6 done: 21 views in `sql/ddl/06_analytics_views.sql` (schema `analytics`), 18 queries `sql/analytics/q01-q18`,
  `scripts/run_analytics.py` -> `results/analytics/*.csv` + `results/ANALYTICS_RESULTS.md` (all marked NEEDS HUMAN VERIFICATION).
- Phase 5 done: `src/agmarknet_dw/quality.py` (57 checks: uniqueness, nulls, validity, FK, reconciliation, row-count change,
  refresh consistency, coverage), `audit.row_disposition` (one outcome per raw row), `scripts/run_quality.py` ->
  `results/DATA_QUALITY_REPORT.md`. Latest: 51 pass / 6 warn / 0 fail. Raddish reclassified to Unverified unit
  (Pune markets report ~Rs 4-40, others per quintal).
- Phase 7 done: `dashboards/app.py` + `dashboards/views/{overview,commodity,geography,volatility,data_quality}.py`,
  queries in `src/agmarknet_dw/dashboard_queries.py`. All 5 pages verified headlessly with streamlit AppTest (no exceptions).
  Screenshots skipped: headless Chrome captured only the loading skeleton.
- Phase 8 (part): `scripts/export_powerbi.py` -> `exports/powerbi/*.csv` (26 objects, git-ignored).
- Phase 9 done: 103 pytest tests (extract, cleaning, transformations, dim/fact loading, idempotency/incremental/rebuild/
  rollback, RI + constraints, SQL calculations vs expected values derived from the synthetic data, DQ, dashboard queries + headless page runs, export).
  Synthetic data (clearly labelled, tests only) in `tests/synthetic_data.py`. Test DBs `agmarknet_dw_test[_scratch]` are
  created and dropped by fixtures.
- Phase 10 done: README, Makefile, docs/{ARCHITECTURE,DATA_MODEL,ETL_PIPELINE,KPI_DEFINITIONS,POWER_BI_SETUP,
  PROJECT_EXPLANATION,INTERVIEW_PREPARATION (25 Qs),IMPLEMENTATION_REPORT}.md.
  Clean end-to-end rerun from a freshly created `agmarknet_dw`: run 1 success (143,980 facts), run 2 no_new_data,
  DQ 52 pass / 6 warn / 0 fail (58 checks), 18 queries, 26 exports, 103 tests passed.
- Phase 11 done: pre-push check `git ls-files | grep -Ei '(^|/)\.env$|data/raw|\.venv|exports/'` printed nothing;
  no local paths/usernames in tracked files. Created PRIVATE repo `Data-Warehouse-and-Business-Intelligence-System` with `gh` and pushed `main`.

## Next (for the project owner)
1. Review the 29 `needs_review` rows in `data/reference/market_aliases.csv`; approve merges with `rule=manual`, then
   `python scripts/run_pipeline.py --rebuild`.
2. Verify inferred units/groups in `data/reference/commodity_reference.csv` (mark reviewed rows `source=manual`).
3. Confirm or correct the analytical results in `results/ANALYTICS_RESULTS.md` (all NEEDS HUMAN VERIFICATION).
4. Build the Power BI report on Windows following `docs/POWER_BI_SETUP.md` and validate it against section 7 there.
5. Add the 2024 files to `data/raw/` and run `python scripts/run_pipeline.py`.
