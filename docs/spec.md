# CLAUDE CODE TASK: BUILD A COMPLETE DATA WAREHOUSE AND BUSINESS INTELLIGENCE SYSTEM

You are an autonomous senior data engineer, analytics engineer, SQL developer, and business intelligence architect.

Build a complete, GitHub-ready data warehouse and business intelligence project from scratch.

**Project name:** Data Warehouse and Business Intelligence System

**Repository folder:** `data-warehouse-bi-system`

Work inside the current VS Code workspace.

Do not create only a dashboard or SQL script collection. Build the entire data pipeline, warehouse, analytical layer, dashboard integration, testing, and documentation.

## 1. Objective

Build an end-to-end analytical system that transforms raw agricultural commodity price observations into a structured data warehouse and interactive business intelligence reports.

The project must demonstrate:

- Data ingestion
- ETL/ELT
- Data cleaning
- Dimensional modelling
- PostgreSQL
- Analytical SQL
- Data quality testing
- KPI development
- Power BI integration
- Dashboard design

This project must focus on data engineering and BI rather than LLM-based SQL generation.

## 2. Technology stack

Use:

- Python
- Pandas
- PostgreSQL
- SQLAlchemy
- SQL
- Power BI
- Pytest
- Optional dbt if it adds meaningful value
- Streamlit or another free dashboard alternative for local execution on macOS

The development environment is a MacBook.

Power BI Desktop is primarily a Windows application. Do not assume it can be installed natively on macOS.

Implement a working macOS-compatible dashboard and provide Power BI-compatible data models, measures, and setup instructions.

If Power BI Desktop is available through an appropriate Windows environment, provide instructions for creating the Power BI report.

Do not claim that a `.pbix` file has been generated unless it actually exists and is verified.

## 3. Dataset

Use Agmarknet Variety-wise Daily Market Prices from data.gov.in.

Implement a data ingestion system supporting CSV files.

Clean:

- State names
- District names
- Market names
- Commodity names
- Variety names
- Dates
- Missing values
- Duplicates
- Numeric price fields

Verify price units and observation grain.

Provide a synthetic demonstration dataset if the real source is inaccessible.

## 4. Data architecture

Implement the following layers:

Raw source → Staging → Transformation → Dimensional warehouse → Analytical views → Dashboard.

Separate the raw source from the analytical model.

## 5. Warehouse schema

Implement a star schema with suitable tables:

- `fact_market_prices`
- `dim_date`
- `dim_market`
- `dim_commodity`
- `dim_variety`

Use surrogate keys where appropriate.

Define:

- Fact-table grain
- Dimension attributes
- Primary keys
- Foreign keys
- Unique constraints
- Indexes
- Null handling
- Date dimension

Explain the differences between operational normalisation and dimensional modelling.

## 6. ETL pipeline

Build reusable Python scripts for:

1. Extracting raw data.
2. Loading staging tables.
3. Cleaning records.
4. Standardising identifiers.
5. Loading dimension tables.
6. Loading the fact table.
7. Checking referential integrity.
8. Recording processing statistics.

Make the pipeline idempotent where practical.

Repeated execution should not create duplicate fact records.

Include logging and meaningful error handling.

## 7. Analytical SQL

Create at least 15 analytical SQL queries covering:

- Monthly average commodity prices
- State-wise price comparisons
- Market-wise price variation
- Commodity price trends
- Highest and lowest reported prices
- Price dispersion
- Month-over-month changes
- Rolling averages
- Seasonal patterns
- Reporting coverage

Use joins, common table expressions, window functions, and aggregations where appropriate.

Create reusable analytical views.

## 8. KPI design

Define metrics such as:

- Number of reporting markets
- Number of commodities
- Number of observations
- Average reported modal price
- Price variation
- Month-over-month price changes
- Reporting completeness

Document formulas and aggregation rules.

Do not invent sales, revenue, transaction volume, or market share from price observations.

Clearly distinguish unweighted averages of market reports from transaction-weighted prices.

## 9. Dashboard

Build a complete interactive dashboard with pages for:

### Overview
Dataset coverage, reporting markets, commodities, and summary indicators.

### Commodity analysis
Price trends, commodity comparisons, and filters.

### Geographic analysis
State and market comparisons.

### Price volatility
Variation over time and across markets.

### Data quality
Missing observations, incomplete periods, and reporting gaps.

Use a professional layout with consistent labels and units.

Implement a working macOS-compatible version.

Provide a Power BI implementation guide with model relationships and DAX measures.

## 10. Data quality framework

Implement checks for:

- Duplicate records
- Null values
- Invalid dates
- Invalid price values
- Primary-key uniqueness
- Foreign-key integrity
- Source-to-warehouse row reconciliation
- Unexpected changes in row counts
- Data refresh consistency

Generate a data quality report.

## 11. Testing

Create tests for:

- Extraction
- Cleaning
- Transformations
- Dimension loading
- Fact loading
- Idempotency
- SQL calculations
- Referential integrity
- Dashboard data queries

Use a temporary or test database where appropriate.

## 12. Repository structure

Create:

- `src/`
- `sql/`
- `data/`
- `dashboards/`
- `scripts/`
- `tests/`
- `configs/`
- `results/`
- `docs/`
- `README.md`
- Dependency files
- `.env.example`
- `.gitignore`

## 13. Documentation

Create:

- `docs/ARCHITECTURE.md`
- `docs/DATA_MODEL.md`
- `docs/ETL_PIPELINE.md`
- `docs/KPI_DEFINITIONS.md`
- `docs/POWER_BI_SETUP.md`
- `docs/PROJECT_EXPLANATION.md`
- `docs/INTERVIEW_PREPARATION.md`
- `docs/IMPLEMENTATION_REPORT.md`

Include an entity-relationship diagram, pipeline diagram, and at least 20 interview questions.

## 14. Completion criteria

The project must have a working ingestion pipeline, populated warehouse, analytical SQL layer, data quality checks, and a functioning local dashboard.

Run the pipeline and tests.

If Power BI Desktop cannot run in the environment, complete the macOS dashboard and Power BI-compatible specifications without pretending that Power BI was executed.

Provide commands to initialise, load, test, and launch the project.

Begin implementation immediately.

## 15. Environment and data specifics (added by project owner)

This section overrides any conflicting instruction in sections 1–14.

### Environment
- macOS (Apple Silicon, 16 GB RAM). Create the virtual environment in `.venv`
  with Python 3.12 (`python3.12 -m venv .venv`), NOT the system default Python 3.15.
- PostgreSQL 19 via Postgres.app on localhost:5432, superuser = my macOS username,
  no password. Create and use a NEW database named `agmarknet_dw`. NEVER modify,
  drop, or write to any other database — in particular `agmarknet`, which belongs
  to a different project.
- No LLM is needed for this project. Do not use Ollama.
- The workspace already contains `docs/spec.md` and `data/raw/`. Do not delete or
  modify these. Build the project around them.

### Power BI
- Power BI Desktop cannot run on this Mac. Do NOT create or claim a `.pbix` file.
- Build the full Streamlit dashboard (all five pages) as the working dashboard.
- In `docs/POWER_BI_SETUP.md`, give step-by-step instructions I can follow later on
  a Windows PC: how to connect to PostgreSQL (and, as an alternative, to CSV
  exports of the warehouse tables/views), table relationships, every DAX measure
  with its formula, and the recommended page layout matching the Streamlit pages.
- Provide a script that exports the dimension tables, fact table, and analytical
  views to `exports/powerbi/` as CSV (git-ignored) for that alternative.

### Data
- Real Agmarknet data, already downloaded manually from data.gov.in. Do not attempt
  automatic download. Files in `data/raw/`:
  - `nashik.csv` (Maharashtra, 33,685 rows)
  - `pune.csv` (Maharashtra, 84,889 rows)
  - `bengaluru.csv` (Karnataka, 9,220 rows)
  - `kolar.csv` (Karnataka, 20,699 rows)
- All files cover 01/01/2025 to 31/10/2026, all commodities.
- Columns: Arrival_Date (DD/MM/YYYY), Commodity, Commodity_Code, District, Grade,
  Market, Max_Price, Min_Price, Modal_Price, State, Variety.
- More files (e.g. the same districts for 2024) may be added to `data/raw/` later.
  Design the pipeline so new files can be loaded incrementally without creating
  duplicate fact rows.
- Do not generate synthetic data unless it is only for automated tests, clearly labelled.

### Known data issues (found in an earlier project; re-profile and confirm yourself)
1. Market renaming around Nov 2025, e.g. `Nasik` → `Nasik APMC` → `APMC Nasik `
   (trailing space). Same pattern for many markets.
2. Some Commodity_Codes have 2–3 spellings of the commodity name.
3. Grade has about 8 distinct values, not 3.
4. Thousands of exact duplicate rows and several hundred conflicting duplicate groups.
5. A small number of rows with zero prices or Min <= Modal <= Max violations.
6. Variety is "Other" in most rows.
7. There is no price-unit column. Most commodities are Rs/quintal, but some
   (e.g. livestock) are per head. KPIs and charts must never average or compare
   prices across different units; identify and separate such commodities.

### Modelling and cleaning rules
- Fact grain: one row per (date, market, commodity, variety, grade). Add a small
  `dim_grade` dimension. State and district are attributes of `dim_market`.
- Market standardisation: a reviewable mapping file
  `data/reference/market_aliases.csv` (raw_name → canonical_name, district, rule,
  confidence). Auto-merge only clear variants (whitespace, "APMC" prefix/suffix,
  date-based renames with no overlap). Flag uncertain merges as `needs_review`
  and leave them unmerged.
- Standardise commodity names by Commodity_Code.
- Duplicates: drop exact duplicates; for conflicting prices keep the first
  occurrence; log every conflict. Quarantine invalid price rows; log them.
- KPIs are unweighted averages of market reports. Never call them transaction-weighted.

### Workflow rules
- Initialise git at the start. Commit after each completed phase with a clear
  message. At the end, create a NEW PRIVATE GitHub repo named
  `agmarknet-price-warehouse-bi` with `gh` and push to it.
- NEVER push to, modify, or delete any existing GitHub repository. NEVER use
  `git push --force` or `--force-with-lease`. If the repo name is already taken
  or any push fails, stop, record it in PROGRESS.md, and leave the push to me.
- Before pushing, run `git ls-files | grep -Ei '(^|/)\.env$|data/raw|\.venv|exports/'`
  and push only if it prints nothing.
- Never commit `.env`, credentials, `data/raw/`, `.venv/`, or `exports/`.
- Maintain `PROGRESS.md`: after each phase, record what is done and what is next,
  so a new session can resume if this one stops.
- Mark all analytical SQL results used as reference checks as
  "NEEDS HUMAN VERIFICATION" until I confirm them. Never describe anything you
  wrote as "hand-written", "manually verified", or "human-reviewed".
- Screenshots are optional. If capturing them needs system permissions or
  modifying other apps, skip them and say so in the README.