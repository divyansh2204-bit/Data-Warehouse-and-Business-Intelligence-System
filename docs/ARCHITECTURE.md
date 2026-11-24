# Architecture

## Layers

The system follows the layered flow *raw source → staging → transformation → dimensional warehouse →
analytical views → dashboard*. Each layer lives in its own PostgreSQL schema in the database
`agmarknet_dw`.

| Layer | Schema / location | Purpose | Written by |
|---|---|---|---|
| Source | `data/raw/*.csv` | Files downloaded manually from data.gov.in (never modified) | — |
| Raw | `raw.market_price_raw` | Every CSV line stored **as text, exactly as received**, with file id and row number | `loaders.load_raw_rows` (COPY) |
| Reference | `ref.*` ← `data/reference/*.csv` | Reviewed market aliases, commodity names, units and groups, grades | `loaders.load_reference_tables` |
| Staging | `staging.market_price_clean` | Typed, cleaned, standardised rows of the current run, with a validation and dedup outcome per row | `transform.transform` → `loaders.load_staging` |
| Warehouse | `dw.*` | Star schema: `fact_market_prices` + `dim_date`, `dim_market`, `dim_commodity`, `dim_variety`, `dim_grade` | `loaders.load_dimensions`, `loaders.load_fact` |
| Analytics | `analytics.v_*` (21 views) | Reusable, unit-safe aggregates for BI tools and SQL | `sql/ddl/06_analytics_views.sql` |
| Audit | `audit.*` | Run log, step statistics, source-file register, per-row dispositions, quarantine, conflicts, row-count snapshots, DQ results | all steps |
| Presentation | `dashboards/` (Streamlit), `exports/powerbi/` (CSV) | Interactive dashboard; Power BI hand-off | `dashboard_queries`, `export` |

Raw data is never overwritten. Because the raw layer keeps every original value, the whole warehouse
can be re-derived from it with `run_pipeline.py --rebuild` after reference data changes, without
re-reading the files.

## Pipeline diagram

```mermaid
flowchart LR
    subgraph Source
        F[data/raw/*.csv]
        R[data/reference/*.csv<br/>reviewed mappings]
    end
    subgraph PostgreSQL agmarknet_dw
        RAW[(raw.market_price_raw<br/>text as received)]
        REF[(ref.market_alias<br/>ref.commodity<br/>ref.grade)]
        STG[(staging.market_price_clean<br/>typed + outcome per row)]
        subgraph dw [dw star schema]
            DD[dim_date]
            DM[dim_market]
            DC[dim_commodity]
            DV[dim_variety]
            DG[dim_grade]
            FACT[[fact_market_prices]]
        end
        AN[analytics.v_* views]
        AUD[(audit: etl_run, source_file,<br/>row_disposition, quarantine_rows,<br/>price_conflicts, dq_result)]
    end
    F -- "1 extract<br/>SHA-256 skip" --> RAW
    R --> REF
    RAW -- "2-4 clean, standardise,<br/>validate, dedup (pandas)" --> STG
    REF --> STG
    STG -- "5 upsert dims" --> DD & DM & DC & DV & DG
    STG -- "6 insert fact<br/>ON CONFLICT DO NOTHING" --> FACT
    DD & DM & DC & DV & DG --> FACT
    FACT --> AN
    STG -. quarantine / conflicts .-> AUD
    FACT -. "7 RI checks, 8 stats" .-> AUD
    AN --> ST[Streamlit dashboard]
    AN --> PBI[Power BI<br/>PostgreSQL or CSV export]
    AUD --> DQ[Data-quality checks<br/>results/DATA_QUALITY_REPORT.md]
```

ASCII version:

```
 data/raw/*.csv ─(1 extract: new files only, by SHA-256)──► raw.market_price_raw (text)
                                                                │
 data/reference/*.csv ─► ref.* ─────────────┐                   │ (2) clean values
                                            ▼                   ▼ (3) standardise market/commodity
                                  staging.market_price_clean ◄──┘ (4) validate → quarantine; dedup
                                            │
                     (5) dims upsert ───────┼──────► dw.dim_date / dim_market / dim_commodity / dim_variety / dim_grade
                     (6) fact insert ───────┴──────► dw.fact_market_prices  (unique grain, FKs, CHECKs)
                     (7) RI checks, (8) stats, row counts ──► audit.*
                                            │
                                 analytics.v_* views ──► Streamlit (5 pages) │ Power BI (PostgreSQL / CSV)
```

## Run semantics

- **One transaction per run.** Extraction, staging, dimensions, fact and audit logs either all commit or
  all roll back. The run itself is recorded in `audit.etl_run` through a separate connection, so a failed
  run is still logged as `failed` with its error message.
- **Serialised runs.** `pg_advisory_xact_lock` stops two pipeline runs from interleaving.
- **Idempotent.** Each file's content hash is registered in `audit.source_file` (unique `file_sha256`).
  Re-running skips known files, and the fact table's unique grain constraint makes a duplicate fact row
  impossible even if the same rows arrive in a new file.
- **Incremental.** New files are processed on their own. Rows whose grain already exists in the
  warehouse are classified as `duplicate_of_existing` or `conflict_with_existing`. The existing row,
  which is the first occurrence, is kept.
- **Rebuild.** `--rebuild` truncates staging, the dimensions, the fact table and the per-row audit tables,
  then reprocesses all raw rows in original file order. Use it after editing reference files.

## Technology

| Concern | Choice | Why |
|---|---|---|
| Storage and SQL | PostgreSQL 19 (Postgres.app) | Window functions, `percentile_cont`, `FILTER`, generated columns, `COPY` |
| Pipeline | Python 3.12, pandas 3, SQLAlchemy 2, psycopg 3 | Cleaning logic is unit-testable in pandas; set-based loads in SQL; `COPY` for bulk speed |
| Dashboard | Streamlit + Plotly | Runs natively on macOS; multipage navigation; interactive charts |
| BI hand-off | Power BI guide + CSV export | Power BI Desktop is Windows-only |
| Tests | pytest + Streamlit AppTest | Unit, integration (real PostgreSQL test databases) and headless UI tests |
| dbt | Not used | The transformation logic is Python-heavy (fuzzy alias rules, per-row lineage), and a single SQL DDL layer for views was simpler to test here. dbt would add value with more SQL models, multiple environments or a team workflow. |

## Performance

A full load of 148,493 rows takes about 4–5 s on an Apple Silicon laptop; every analytical view
answers in under 0.4 s. The database is about 115 MB.
