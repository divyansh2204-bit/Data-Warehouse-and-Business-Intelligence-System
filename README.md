# Agmarknet Price Warehouse & BI

An end-to-end **data warehouse and business intelligence system** for Agmarknet *variety-wise daily
market prices* (data.gov.in). Raw CSV files move through a layered PostgreSQL warehouse:
raw → staging → star schema → analytical views. The result feeds a five-page Streamlit dashboard
and a Power BI–ready model. The project covers ingestion, cleaning, dimensional modelling, analytical SQL,
data-quality testing and KPI design. It does not use an LLM.

```
data/raw/*.csv ──► raw (text, as received) ──► staging (typed, cleaned, standardised)
                                             ──► dw star schema ──► analytics views ──► Streamlit / Power BI
                       audit: runs · per-row dispositions · quarantine · conflicts · DQ results
```

## What is in the warehouse

Figures from the current load of the four source files (Nashik, Pune, Bengaluru and Kolar, 01/01/2025–31/10/2026):

| | |
|---|---|
| Source rows | 148,493 in 4 files |
| Fact rows (price observations) | **143,980** |
| Quarantined (invalid prices) | 17 |
| Exact duplicates dropped | 4,076 (created by market renaming windows) |
| Conflicting duplicates discarded | 420 groups (first occurrence kept, all logged) |
| Canonical markets | 73 (from 171 raw spellings); 20 have an unmerged rename **pending review** |
| Commodities | 148 (125 Rs/quintal · 7 Rs/head livestock · 16 unverified unit) |
| Data-quality checks | 58: 52 pass · 6 warn · 0 fail |
| Tests | 103 passing |

Every source row has exactly one recorded outcome (`audit.row_disposition`):
148,493 = 143,980 loaded + 17 quarantined + 4,076 duplicates + 420 conflicts.

## Quick start (macOS)

Prerequisites: Python 3.12 (`python3.12`), PostgreSQL running on `localhost:5432` (e.g. Postgres.app),
and the source CSV files in `data/raw/`.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt && .venv/bin/pip install -e .
cp .env.example .env                      # set PGUSER to your macOS user name

.venv/bin/python scripts/init_db.py       # 1. create database agmarknet_dw + schemas/tables/views
.venv/bin/python scripts/run_pipeline.py  # 2. load (incremental; safe to re-run)
.venv/bin/python scripts/run_quality.py   # 3. data-quality checks -> results/DATA_QUALITY_REPORT.md
.venv/bin/python scripts/run_analytics.py # 4. 18 analytical queries -> results/
.venv/bin/python -m pytest                # 5. tests (create/drop their own test databases)
.venv/bin/streamlit run dashboards/app.py # 6. dashboard at http://localhost:8501
.venv/bin/python scripts/export_powerbi.py  # optional: CSVs for Power BI -> exports/powerbi/
```

The `Makefile` has the same steps (`make init load quality analytics test dashboard`).

**Adding data:** drop new CSV files (for example the same districts for 2024) into `data/raw/` and run
`scripts/run_pipeline.py`. Files whose content was already loaded are skipped by SHA-256 hash. Rows
that already exist in the warehouse are never duplicated: identical rows are counted, and conflicting
rows are logged while the existing row is kept. If new files add market spellings, run
`scripts/build_reference.py`, review the diff of `data/reference/market_aliases.csv`, then run
`scripts/run_pipeline.py --rebuild`.

**Safety:** the code connects only to databases named `agmarknet_dw` or `agmarknet_dw_*`
(`config.assert_safe_db_name`); any other database, including `agmarknet`, is refused.

## Repository layout

| Path | Contents |
|---|---|
| `src/agmarknet_dw/` | Python package: `extract`, `cleaning`, `reference`, `transform`, `loaders`, `pipeline`, `quality`, `analytics`, `dashboard_queries`, `export` |
| `sql/ddl/` | Schemas, audit tables, raw/ref/staging tables, star schema, 21 analytical views |
| `sql/analytics/` | 18 analytical queries (CTEs, window functions, self-joins, pivots) |
| `scripts/` | CLI entry points (init, reference, pipeline, quality, analytics, export, profiling) |
| `dashboards/` | Streamlit app: Overview · Commodity analysis · Geographic analysis · Price volatility · Data quality |
| `data/reference/` | Reviewable mappings: market aliases, commodity names/units/groups, grades |
| `data/raw/` | Source CSVs (git-ignored, not committed) |
| `configs/pipeline.yaml` | Paths, source layout, cleaning and DQ thresholds |
| `results/` | Generated profile, DQ report and analytical results (marked NEEDS HUMAN VERIFICATION) |
| `tests/` | 103 pytest tests; synthetic test data in `tests/synthetic_data.py` (tests only) |
| `docs/` | Architecture, data model, ETL, KPIs, Power BI guide, explanation, interview prep, implementation report |

## Key design decisions

- **Grain:** one fact row per (arrival date, market, commodity, variety, grade). State and district are
  attributes of `dim_market`.
- **Units:** the source has no unit column. Units are inferred per commodity (`Rs/quintal`, `Rs/head`,
  or `Unverified`) and carried on every price view. The dashboard makes you choose one unit before any
  price chart is drawn, so prices in different units are never averaged or compared together.
- **Averages are unweighted means of market price reports.** They are not transaction-weighted, because
  the source has no quantities. Nothing in the project derives sales, revenue, volume or market share.
- **Market names:** whitespace and "APMC" prefix/suffix variants are merged automatically. Possible
  renames are left unmerged and flagged `needs_review`, with evidence (shares of identical same-day
  prices) in `market_aliases.csv`.
- **Duplicates:** exact duplicates are dropped. For conflicting duplicates the first occurrence (file
  load order, then row number) is kept and every conflicting row is logged in `audit.price_conflicts`.

## Power BI report

The report is in [`docs/powerbi/agmarknet_bi.pbix`](docs/powerbi/agmarknet_bi.pbix). It was built from
the CSV exports following [`docs/POWER_BI_SETUP.md`](docs/POWER_BI_SETUP.md). Opening the `.pbix`
requires Power BI Desktop on Windows.

- **Overview:** KPI cards, monthly observations and reporting markets by state, a market table, and
  observations by commodity group.
- **Commodity analysis:** monthly average modal price, daily price with 7-day and 30-day rolling
  averages, like-for-like month-over-month %, and a seasonal index.
- **Geographic analysis:** average modal price by state and district, and each market's premium
  over the average of all markets.
- **Price volatility:** cross-market price dispersion (CV %), average within-report price spread, and
  a ranking of day-to-day price volatility.
- **Data quality:** DQ check counts and results, reporting gaps, and trading-day coverage by market
  and month.

![Overview](docs/powerbi/p1_overview.png)
![Commodity analysis](docs/powerbi/p2_commodity_analysis.png)
![Geographic analysis](docs/powerbi/p3_geographic_analysis.png)
![Price volatility](docs/powerbi/p4_price_volatility.png)
![Data quality](docs/powerbi/p5_data_quality.png)

## Screenshots

This section covers the Streamlit dashboard only; the Power BI report screenshots are in the section
above. No Streamlit screenshots are included. A headless Chrome capture only showed Streamlit's loading skeleton, because the app
streams its content over a websocket after page load. Capturing reliable screenshots would need an
interactive browser or extra tooling, so this step was skipped. All five pages are instead exercised
automatically by `tests/test_dashboard.py` (Streamlit `AppTest`), which checks they render without errors.

## Verification status

Analytical results in `results/` and the inferred units and commodity groups in `data/reference/` were
generated automatically and are marked **NEEDS HUMAN VERIFICATION** until the project owner confirms them.

## Documentation

[Architecture](docs/ARCHITECTURE.md) · [Data model](docs/DATA_MODEL.md) · [ETL pipeline](docs/ETL_PIPELINE.md) ·
[KPI definitions](docs/KPI_DEFINITIONS.md) · [Power BI setup](docs/POWER_BI_SETUP.md) ·
[Project explanation](docs/PROJECT_EXPLANATION.md) · [Interview preparation](docs/INTERVIEW_PREPARATION.md) ·
[Implementation report](docs/IMPLEMENTATION_REPORT.md) · [Progress log](PROGRESS.md)
