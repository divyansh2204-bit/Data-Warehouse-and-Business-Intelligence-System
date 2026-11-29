# Implementation report

Date: 2026-11-24. Spec: `docs/spec.md` (section 15 overrides sections 1–14).

## 1. Completion against the spec

| Spec item | Status | Where |
|---|---|---|
| Data ingestion (CSV) | Done | `extract.py`, `raw.market_price_raw`, SHA-256 file register |
| ETL/ELT, cleaning of states, districts, markets, commodities, varieties, dates, missing values, duplicates, prices | Done | `cleaning.py`, `transform.py`, `loaders.py` |
| Price units and grain verified | Done; units **inferred** (NEEDS HUMAN VERIFICATION) | `results/data_profile.md`, `data/reference/commodity_reference.csv` |
| Layers raw → staging → transformation → warehouse → views → dashboard | Done | schemas `raw`, `ref`, `staging`, `dw`, `analytics`, `audit` |
| Star schema: `fact_market_prices`, `dim_date`, `dim_market`, `dim_commodity`, `dim_variety`, plus `dim_grade` (section 15) | Done | `sql/ddl/05_warehouse.sql`, `docs/DATA_MODEL.md` |
| Keys, FKs, unique constraints, indexes, null handling, date dimension, normalisation vs dimensional | Done | `docs/DATA_MODEL.md` |
| ETL steps 1–8 (extract, staging, clean, standardise, dims, fact, RI, stats) | Done | `pipeline.py` |
| Idempotent and incremental; no duplicate facts on re-run | Done and tested | `tests/test_idempotency.py` |
| Logging and error handling | Done | `logging_utils.py`, `audit.etl_run`, single-transaction runs |
| ≥ 15 analytical queries plus reusable views | 18 queries, 21 views | `sql/analytics/`, `sql/ddl/06_analytics_views.sql` |
| KPI definitions (unweighted vs transaction-weighted, no invented sales or volume) | Done | `docs/KPI_DEFINITIONS.md` |
| Dashboard with 5 pages (macOS) | Done (Streamlit) | `dashboards/` |
| Power BI guide (connection, relationships, DAX, layout) | Done; **not executed in Power BI** | `docs/POWER_BI_SETUP.md` |
| Power BI CSV export script | Done | `scripts/export_powerbi.py` → `exports/powerbi/` (git-ignored) |
| Data quality framework plus report | 58 checks | `quality.py`, `results/DATA_QUALITY_REPORT.md` |
| Tests (extraction, cleaning, transformations, dims, fact, idempotency, SQL, RI, dashboard queries) | 103 passing | `tests/` |
| Repository structure, dependency files, `.env.example`, `.gitignore` | Done | root |
| Documentation (8 docs, ER diagram, pipeline diagram, ≥ 20 interview questions) | Done (25 questions) | `docs/` |
| Market alias file with rule and confidence; uncertain merges flagged, not merged | Done | `data/reference/market_aliases.csv` |
| Commodity names standardised by code | Done | `commodity_reference.csv`, `dim_commodity` |
| Duplicates: drop exact, keep first conflict, log all; quarantine invalid prices | Done | `audit.price_conflicts`, `audit.quarantine_rows` |
| Git commits per phase; `PROGRESS.md` | Done | `git log` |
| `.pbix` | **Not created** (as required). Update 2026-11-29: the .pbix was later built on Windows; see docs/powerbi/ and docs/POWER_BI_SETUP.md. | — |

## 2. Verified results (clean end-to-end run on 2026-11-24)

Commands executed in order on a freshly created `agmarknet_dw`:

```
scripts/init_db.py              -> database created, DDL applied
scripts/run_pipeline.py         -> run 1: success, 4 files, 148,493 raw rows, 143,980 fact rows (~6 s)
scripts/run_pipeline.py         -> run 2: no_new_data (all 4 files skipped by hash)
scripts/run_quality.py          -> 58 checks: 52 pass, 6 warn, 0 fail
scripts/run_analytics.py        -> 18 queries executed
scripts/export_powerbi.py       -> 26 objects exported
python -m pytest                -> 103 passed
```

Reconciliation (`audit.row_disposition`):

| File | Raw | Loaded | Quarantined | Duplicates | Conflicts |
|---|---|---|---|---|---|
| bengaluru.csv | 9,220 | 9,215 | 5 | 0 | 0 |
| kolar.csv | 20,699 | 20,631 | 11 | 56 | 1 |
| nashik.csv | 33,685 | 32,349 | 1 | 981 | 354 |
| pune.csv | 84,889 | 81,785 | 0 | 3,039 | 65 |
| **Total** | **148,493** | **143,980** | **17** | **4,076** | **420** |

Data-quality warnings (properties of the source, not defects):

| Check | Observed |
|---|---|
| Commodities with unverified units | 16 |
| Rs/quintal reports > 20× from the commodity median | 5 |
| Market reporting gaps > 14 days | 142 |
| Market-months with no report inside the active span | 91 |
| Markets below 50% trading-day coverage in Oct 2026 | 20 |
| Canonical markets with a rename pending review | 20 |

The dashboard was verified with Streamlit `AppTest`: all five pages render and show charts and tables
without exceptions, both on the real warehouse and on the synthetic test database. The page *layout*
has not been visually inspected through screenshots (see section 5).

## 3. Confirmation of the known data issues (section 15)

| # | Reported issue | Finding |
|---|---|---|
| 1 | Market renaming around Nov 2025 (`Nasik` → `Nasik APMC` → `APMC Nasik `) | Confirmed. 171 raw spellings → 73 markets. Old names end about 1–4 Nov 2025, `… APMC` names run Nov 2025 – early Sep 2026, and `APMC … ` names (often with a trailing space) start in Aug 2026. Renaming windows overlap by a few days to a month, which causes duplicates |
| 2 | 2–3 spellings per Commodity_Code | Confirmed: 19 codes (e.g. code 49 has three spellings) |
| 3 | About 8 grades | Confirmed: exactly 8 |
| 4 | Thousands of exact duplicates, hundreds of conflicting groups | Refined: only **58** exact duplicates on raw columns, but **4,076** after market standardisation; **420** conflicting groups |
| 5 | Zero prices / order violations | Confirmed: 8 rows with zero prices, 15 with modal outside [min, max], 1 with min > max; 17 distinct rows quarantined |
| 6 | Variety mostly "Other" | Confirmed: 70.9% of raw rows |
| 7 | No unit column; livestock per head | Confirmed: 7 livestock codes set to Rs/head. Also found per-bunch / mixed-unit reporting in leafy vegetables, flowers, coconuts and **Raddish**, where Pune-district markets report about Rs 4–40 against Rs 300–4,200 elsewhere. 16 codes marked Unverified |

## 4. Decisions and deviations

- **Repository folder:** the spec's section 1 names `data-warehouse-bi-system`, but the project was built
  in the existing workspace `agmarknet-price-warehouse-bi`, following section 15 ("Build the project around them").
  The GitHub repository is now named Data-Warehouse-and-Business-Intelligence-System.
- **Test databases:** tests create and drop `agmarknet_dw_test` and `agmarknet_dw_test_scratch` (new,
  project-owned databases, as section 11 asks for a test database). The production code refuses any other
  database name. `agmarknet` was never connected to or modified.
- **No date-based renames were auto-merged** on the current data. Every similar-name pair either
  overlaps in time or is ambiguous (one name matching several), so all 29 affected raw names are
  flagged `needs_review` with evidence. The `date_rename_no_overlap` rule is implemented and covered by tests.
- **dbt was not used** (optional in the spec). The reason is in `docs/ARCHITECTURE.md`.
- **Extra dimension attributes:** Indian fiscal year and IMD climatological seasons on `dim_date`; lineage
  and review flags on `dim_market`; unit and group on `dim_commodity`.
- **The `price_unit` classification** is a reviewable reference file, not hard-coded SQL. Changing a unit
  takes one edit followed by `--rebuild`.

## 5. Not done / limitations

- **No `.pbix`.** Power BI Desktop is not available on macOS. The DAX in `POWER_BI_SETUP.md` has not been
  executed. Section 7 of that guide lists SQL reference values to validate against.
  Update 2026-11-29: the .pbix was later built on Windows; see docs/powerbi/ and docs/POWER_BI_SETUP.md.
- **Screenshots skipped.** Headless Chrome captured only Streamlit's loading skeleton, because content
  streams over a websocket after page load. Reliable capture would need an interactive browser session.
- **NEEDS HUMAN VERIFICATION:** all analytical results in `results/` (`ANALYTICS_RESULTS.md`,
  `results/analytics/*.csv`); the inferred `price_unit`, `unit_confidence` and `commodity_group` in
  `commodity_reference.csv`; and the 29 alias rows flagged `needs_review`.
- Seasonality rests on at most two observations per calendar month (one for Nov–Dec).

## 6. How to resume or extend

- Add files: drop CSVs into `data/raw/` and run `scripts/run_pipeline.py`.
- Review market merges: edit `data/reference/market_aliases.csv` (`rule=manual`), then run `--rebuild`.
- Correct units: edit `data/reference/commodity_reference.csv` (`source=manual`), then run `--rebuild`.
- Progress log: `PROGRESS.md`.
