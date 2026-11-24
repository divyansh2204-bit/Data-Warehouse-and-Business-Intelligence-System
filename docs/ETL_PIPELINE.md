# ETL pipeline

Entry point: `python scripts/run_pipeline.py [--rebuild] [--raw-dir DIR]` → `agmarknet_dw.pipeline.run_pipeline`.

## Steps

| # | Step | Module / function | What happens |
|---|---|---|---|
| 0 | Reference data | `loaders.load_reference_tables` | `data/reference/*.csv` are loaded into `ref.*` (truncate + COPY) |
| 1 | Extract | `extract.discover_files`, `read_source_csv`; `loaders.register_source_file`, `load_raw_rows` | Files are listed alphabetically and hashed with SHA-256. Known hashes are skipped. New files are read **as text** (no type inference, BOM-safe) with column validation, registered in `audit.source_file` with a `load_order`, and COPYed into `raw.market_price_raw` |
| 2 | Load staging input | `loaders.read_raw_for_processing` | Raw rows of this run (or all rows on `--rebuild`), ordered by file load order and row number |
| 3 | Clean | `cleaning.clean_frame` | Unicode NFKC, whitespace collapse, ALL-CAPS place names → Title Case, DD/MM/YYYY parsing, price parsing (commas, blanks), commodity-code parsing, blank variety/grade → `Unknown` |
| 4 | Standardise identifiers | `transform.standardise_markets`, `standardise_commodities` | `(district, raw market)` → canonical market via `market_aliases.csv` (fallback: APMC/whitespace rule + warning). `Commodity_Code` → canonical commodity name |
| 5 | Validate | `cleaning.quarantine_reasons` | Reason codes: `missing_required_field`, `invalid_date`, `invalid_commodity_code`, `non_numeric_price`, `non_positive_price`, `min_greater_than_max`, `modal_outside_min_max` |
| 6 | Deduplicate | `cleaning.deduplicate` | At the fact grain: exact duplicates dropped; conflicting groups keep the first occurrence; every conflict row is returned for logging |
| 7 | Staging + audit | `loaders.load_staging`, `log_quarantine`, `log_batch_conflicts` | All rows go to staging with `dedup_status`; quarantined rows are logged with their raw values; conflicts are logged with a `kept` flag |
| 8 | Dimensions | `loaders.load_dimensions` | `dw.ensure_dim_date` (full years); `INSERT … ON CONFLICT` for markets, varieties and grades; commodity upsert (type 1) from `ref.commodity` |
| 9 | Fact | `loaders.load_fact` | Staged rows are joined to dimension keys (aborts if any row fails to resolve). Rows whose grain already exists are classified as identical or conflicting (conflicts logged as `vs_warehouse`). Then `INSERT … ON CONFLICT ON CONSTRAINT uq_fact_grain DO NOTHING`, and per-row dispositions are written |
| 10 | Market attributes | `loaders.refresh_market_attributes` | Raw spellings, review flags and first/last report dates recalculated on `dim_market` |
| 11 | Referential integrity | `loaders.check_referential_integrity` | Orphan checks for every FK plus a duplicate-grain check; any violation raises and rolls back |
| 12 | Statistics | `loaders.record_stats`, `snapshot_row_counts` | Metrics per step in `audit.etl_step_stats`; table row counts in `audit.table_row_counts` |

## Reconciliation built into the run

The run aborts (and rolls back) unless all of these hold:

```
raw rows read            = staged rows
staged rows              = quarantined + exact duplicates + conflicts discarded + kept
kept                     = inserted + already-in-warehouse (identical) + already-in-warehouse (conflicting)
kept rows with dim keys  = kept rows
orphans / duplicate grain = 0
```

Afterwards, `audit.row_disposition` holds exactly one outcome per raw row. The DQ checks
`REC_EVERY_RAW_ROW_ACCOUNTED` and `REC_LOADED_EQUALS_FACT` re-verify this at any time.

## Results of the current load

From `audit.etl_step_stats` for the latest rebuild:

| Metric | Value |
|---|---|
| Raw rows | 148,493 |
| Quarantined | 17 (8 modal outside [min, max]; 7 zero price that is also outside the range; 1 zero price; 1 min > max) |
| Exact duplicates dropped | 4,076 |
| Conflicting groups / rows discarded | 420 / 420 (840 rows logged) |
| Fact rows inserted | 143,980 |
| Dimension members | 730 dates · 73 markets · 148 commodities · 160 varieties · 8 grades |
| Runtime | about 4–5 s |

## Market standardisation rules (`data/reference/market_aliases.csv`)

Columns: `raw_name, canonical_name, district, state, rule, confidence, review_flag, candidate_match,
first_seen, last_seen, n_rows, notes`.

| Rule | Auto-merged? | Example |
|---|---|---|
| `identity` | — | `Nasik` → `Nasik` |
| `whitespace` | yes (high) | `Dindori(Vani) ` → `Dindori(Vani)` |
| `apmc_affix` | yes (high) | `Nasik APMC`, `APMC Nasik ` → `Nasik` |
| `date_rename_no_overlap` | yes (medium) | similar names, one-to-one, whose date ranges do not overlap (none in the current data; covered by tests) |
| `needs_review` flag | **no** | similar names with overlapping dates, or ambiguous one-to-many matches, e.g. `Pimpalgaon` / `Pimpalgaon Baswant`, `Mulabagilu` / `Mulbagal`, `Binny Mill (F&V), Bengaluru` / `Binny Mill (FF&V) Bengaluru` |
| `manual` | reviewer decision | any row edited by a person; preserved by `build_reference.py` |

A pair counts as a candidate if the names share their first three letters and have a string-similarity
ratio ≥ 0.75, if one name extends the other, or if they share their first distinctive word. Names with
different parenthetical sub-yards (`Pune` vs `Pune(Manjri)`) are never candidates. For each candidate pair,
the `notes` column records **evidence**: how many same-day (commodity, variety, grade) reports the two
names share and what share of them carry identical prices. Most flagged pairs show 100%, which is a strong
hint that they are the same market. They still stay unmerged until a person confirms.

**To approve a merge:** set `canonical_name` to the target, set `rule` to `manual`, then run
`scripts/run_pipeline.py --rebuild`.

## Duplicates

- **Exact duplicate** = same grain and the same three prices. In the raw data there are only 58, all from
  two spellings of one commodity code. After market standardisation there are 4,076, because during the
  renaming windows (around Nov 2025 and Aug 2026) the same report was published under the old and the
  new market name.
- **Conflicting duplicate** = same grain, different prices. 420 groups. The *first occurrence* (lowest
  file `load_order`, then lowest row number) is kept, and every row of the group is logged in
  `audit.price_conflicts` with `kept = true/false`. Across runs, the row already in the warehouse is
  the first occurrence.

## Units

`data/reference/commodity_reference.csv` gives each commodity code a `price_unit`:

- `Rs/head`: livestock (Cow, Ox, Bull, Calf, She Buffalo, Sheep, Goat).
- `Unverified`: commodities whose prices suggest non-quintal or mixed units: leafy vegetables and herbs
  reported at Rs 2–20, loose flowers, coconuts, and Raddish, which Pune-district markets report at
  about Rs 4–40 while other markets report about Rs 300–4,200.
- `Rs/quintal`: everything else (Agmarknet's default unit; `unit_confidence = assumed`).

`is_quintal_comparable` restricts every cross-commodity view and dashboard comparison.

## Logging and errors

- Console plus a rotating file at `logs/pipeline.log` (git-ignored).
- `SourceFileError` for unreadable files or missing columns. Encoding falls back to latin-1 with a warning.
- Any exception rolls back the run's transaction, marks `audit.etl_run.status = 'failed'` with the error
  text, and re-raises (non-zero exit).
- Unknown market spellings or commodity codes do not fail the run. They are mapped by deterministic
  fallbacks, counted (`market_names_unmapped`, `commodity_codes_unknown`) and logged as warnings.
  Unknown commodity codes get the unit `Unverified` until they are reviewed.
