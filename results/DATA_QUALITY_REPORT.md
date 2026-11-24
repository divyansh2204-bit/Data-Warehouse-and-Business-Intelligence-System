# Data quality report

Generated 2026-11-24 13:57 by `scripts/run_quality.py`. Results are also stored in `audit.dq_run` / `audit.dq_result` (view `analytics.v_dq_latest_results`).

**Summary:** 52 pass · 6 warn · 0 fail (58 checks)

## Warehouse snapshot

- Observations (fact rows): 143,980
- Reporting markets: 73 · commodities: 148 · varieties: 160
- Date range: 2025-01-01 to 2026-10-31 (669 reporting days)
- Observations in non-Rs/quintal commodities: 16,399

## Uniqueness

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `UNQ_FACT_GRAIN` | No duplicate fact rows at the grain (date, market, commodity, variety, grade) | 0 | 0 |  |
| PASS | `UNQ_PK_FACT_MARKET_PRICES` | Primary key dw.fact_market_prices.price_fact_id is unique and not null | 0 | 0 |  |
| PASS | `UNQ_PK_DIM_DATE` | Primary key dw.dim_date.date_key is unique and not null | 0 | 0 |  |
| PASS | `UNQ_PK_DIM_MARKET` | Primary key dw.dim_market.market_id is unique and not null | 0 | 0 |  |
| PASS | `UNQ_PK_DIM_COMMODITY` | Primary key dw.dim_commodity.commodity_id is unique and not null | 0 | 0 |  |
| PASS | `UNQ_PK_DIM_VARIETY` | Primary key dw.dim_variety.variety_id is unique and not null | 0 | 0 |  |
| PASS | `UNQ_PK_DIM_GRADE` | Primary key dw.dim_grade.grade_id is unique and not null | 0 | 0 |  |
| PASS | `UNQ_NK_DIM_MARKET` | Natural key (state, district, market_name) of dw.dim_market is unique | 0 | 0 |  |
| PASS | `UNQ_NK_DIM_COMMODITY` | Natural key commodity_code of dw.dim_commodity is unique | 0 | 0 |  |
| PASS | `UNQ_NK_DIM_VARIETY` | Natural key variety_name of dw.dim_variety is unique | 0 | 0 |  |
| PASS | `UNQ_NK_DIM_GRADE` | Natural key grade_name of dw.dim_grade is unique | 0 | 0 |  |
| PASS | `UNQ_NK_DIM_DATE` | Natural key full_date of dw.dim_date is unique | 0 | 0 |  |
| PASS | `UNQ_COMMODITY_NAME` | Each commodity code maps to exactly one standardised name (and vice versa) | 0 | 0 |  |

## Completeness

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `NULL_FACT_REQUIRED` | No NULLs in required fact columns | 0 | 0 |  |
| PASS | `NULL_DIM_MARKET` | No NULL/blank descriptive attributes in dw.dim_market (market_name, district, state) | 0 | 0 |  |
| PASS | `NULL_DIM_COMMODITY` | No NULL/blank descriptive attributes in dw.dim_commodity (commodity_name, commodity_group, price_unit) | 0 | 0 |  |
| PASS | `NULL_DIM_VARIETY` | No NULL/blank descriptive attributes in dw.dim_variety (variety_name) | 0 | 0 |  |
| PASS | `NULL_DIM_GRADE` | No NULL/blank descriptive attributes in dw.dim_grade (grade_name, grade_description) | 0 | 0 |  |
| PASS | `NULL_UNKNOWN_LABELS` | Fact rows whose variety or grade was blank in the source (labelled 'Unknown') | 0 | informational |  |
| PASS | `NULL_VARIETY_OTHER_PCT` | Share of fact rows with the generic variety 'Other' (%) | 70.50 | informational |  |

## Validity

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `VAL_DATE_RANGE` | Fact dates fall between 2000-01-01 and today | 0 | 0 |  |
| PASS | `VAL_DATE_DIM_CONSISTENT` | dim_date attributes are internally consistent (key, year, month, weekday) | 0 | 0 |  |
| PASS | `VAL_DATE_DIM_CONTIGUOUS` | dim_date has no missing days between its first and last date | 0 | 0 |  |
| PASS | `VAL_PRICE_POSITIVE` | All fact prices are > 0 | 0 | 0 |  |
| PASS | `VAL_PRICE_ORDER` | Min <= Modal <= Max in all fact rows | 0 | 0 |  |
| PASS | `VAL_QUARANTINED_ROWS` | Source rows quarantined for invalid dates/prices/missing fields (logged in audit.quarantine_rows) | 17 | informational | modal_outside_min_max: 8; non_positive_price;modal_outside_min_max: 7; non_positive_price: 1; min_greater_than_max: 1 |
| WARN | `VAL_UNIT_KNOWN` | Commodities whose price unit is unverified (excluded from Rs/quintal comparisons) | 16 | 0 (all units verified) | Astera, Chrysanthemum(Loose), Coconut, Coriander(Leaves), Hippe Seed, Jasmine, Kakada, Marigold(Calcutta), Methi(Leaves), Mint(Pudina), Onion Green, Raddish, Rajgir, Rose(Loose)), Spinach, Tender Coconut |
| WARN | `VAL_SCALE_OUTLIERS` | Rs/quintal reports more than 20x above/below the commodity median (suspected unit errors; flagged, not removed) | 5 | 0 | Cauliflower: 1; Cowpea (Lobia/Karamani): 1; Grapes: 1; Green Chilli: 1; Lime: 1 |

## Referential integrity

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `FK_FACT_ORPHAN_DATE` | Integrity check 'fact_orphan_date' | 0 | 0 |  |
| PASS | `FK_FACT_ORPHAN_MARKET` | Integrity check 'fact_orphan_market' | 0 | 0 |  |
| PASS | `FK_FACT_ORPHAN_COMMODITY` | Integrity check 'fact_orphan_commodity' | 0 | 0 |  |
| PASS | `FK_FACT_ORPHAN_VARIETY` | Integrity check 'fact_orphan_variety' | 0 | 0 |  |
| PASS | `FK_FACT_ORPHAN_GRADE` | Integrity check 'fact_orphan_grade' | 0 | 0 |  |
| PASS | `FK_FACT_ORPHAN_SOURCE_FILE` | Integrity check 'fact_orphan_source_file' | 0 | 0 |  |
| PASS | `FK_FACT_ORPHAN_RAW_ROW` | Integrity check 'fact_orphan_raw_row' | 0 | 0 |  |
| PASS | `FK_DIM_UNUSED_MARKET` | Every market in dim_market has fact rows | 0 | 0 |  |
| PASS | `FK_DIM_UNUSED_COMMODITY` | Every commodity in dim_commodity has fact rows | 0 | 0 |  |

## Reconciliation

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `REC_SOURCE_FILE_ROWS` | Raw rows per file equal the row count registered at extraction | 0 | 0 |  |
| PASS | `REC_EVERY_RAW_ROW_ACCOUNTED` | Every raw row has exactly one disposition (loaded / quarantined / duplicate / conflict) | 0 | 0 |  |
| PASS | `REC_LOADED_EQUALS_FACT` | Raw rows with disposition 'loaded' equal fact rows (and match by raw_id) | 0 | 0 |  |
| PASS | `REC_QUARANTINE_MATCH` | Quarantined dispositions equal rows in audit.quarantine_rows | 0 | 0 |  |
| PASS | `REC_CONFLICTS_LOGGED` | Every discarded conflicting row is present in audit.price_conflicts | 0 | 0 |  |
| PASS | `REC_FILE_BREAKDOWN` | Per-file disposition (raw = loaded + quarantined + duplicates + conflicts) | 148,493 | informational | bengaluru.csv: raw 9220 = loaded 9215 + quarantined 5 + duplicates 0 + conflicts 0; kolar.csv: raw 20699 = loaded 20631 + quarantined 11 + duplicates 56 + conflicts 1; nashik.csv: raw 33685 = loaded 32349 + quarantined 1 + duplicates 981 + conflicts 354; pune.csv: raw 84889 = loaded 81785 + quarantined 0 + duplicates 3039 + conflicts 65 |
| PASS | `REC_EXACT_DUPLICATES` | Exact duplicate source rows dropped | 4,076 | informational |  |
| PASS | `REC_CONFLICT_GROUPS` | Conflicting duplicate groups (same grain, different prices; first occurrence kept) | 420 | informational |  |

## Row-count change

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `RC_FACT_DELTA_MATCHES_INSERTS` | Fact row count after the latest run = previous count + rows inserted by that run | 143,980 | 143980 | run 2: previous 143980, inserted 0, rebuild=False |
| PASS | `RC_FACT_NOT_DECREASED` | Fact row count did not decrease between runs | 0 | >= 0 |  |
| PASS | `RC_MONTHLY_SWINGS` | Months whose observation count changed by more than 50% vs the previous month | 0 | 0 |  |

## Refresh consistency

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| PASS | `REF_LAST_RUN_OK` | The latest ETL run completed successfully |  | success / no_new_data | run 2: no_new_data at 2026-11-24 13:57:01.510014+05:30 |
| PASS | `REF_FACT_RUNS_SUCCESSFUL` | All fact rows were written by runs that completed successfully | 0 | 0 |  |
| PASS | `REF_MAX_DATE_MATCHES_SOURCE` | Latest fact date equals the latest valid date in the raw layer | 0 | 0 |  |
| PASS | `REF_MARKET_DATES_CURRENT` | dim_market first/last report dates agree with the fact table | 0 | 0 |  |
| PASS | `REF_DIM_DATE_COVERS_FACT` | dim_date covers every date present in the fact table | 0 | 0 |  |
| PASS | `REF_REFERENCE_CURRENT` | Market names in the warehouse all come from the reviewed alias file (no fallback mapping) | 0 | 0 |  |

## Coverage

| status | check | description | observed | expected | details |
|---|---|---|---|---|---|
| WARN | `COV_REPORTING_GAPS` | Market reporting gaps longer than 14 days | 142 | 0 | see analytics.v_market_reporting_gaps |
| WARN | `COV_EMPTY_MARKET_MONTHS` | Market-months with no report inside the market's active span (incomplete periods) | 91 | 0 | see analytics.v_market_reporting_coverage |
| WARN | `COV_LOW_COVERAGE_LATEST_MONTH` | Markets reporting on < 50% of district trading days in the latest month | 20 | 0 | Junnar(Bhlhe) (9.7%); Premium Krushi Utpanna Bazar, Nashik (9.7%); Dound (9.7%); Indapur(Bhigwan) (9.7%); Bhor (9.7%); Nira(Saswad) (12.9%); Nira (16.1%); Junnar (19.4%); Dindori(Vani) (29.0%); Umrane (32.3%); Shivsiddha Govind Producer Company Ltd Sanchalit Khajgi Krushi Utpann Bajar Samati-Abhona-Kalwan (35.5%); Srinivasapur (38.7%); Malharshree Khajgi Krushi Utpann Bajar, Chandanpuri Tal Malegaon, Nashik (45.2%); Nampur (45.2%); Junnar(Alephata) (45.2%) |
| WARN | `COV_MARKETS_NEED_REVIEW` | Canonical markets with a possible (unmerged) rename pending human review | 20 | 0 | AGRICULTURE PRODUCE MARKET COMITEE CHANDWAD; Binny Mill (F&V), Bengaluru; Binny Mill (FF&V) Bengaluru; Chandvad; Chandwad; Malharshree Farmers Producer Co Ltd; Malharshree Khajgi Krushi Utpann Bajar, Chandanpuri Tal Malegaon, Nashik; Mulabagilu; Mulbagal; Perfect Krishi Market Yard; Perfect Krishi Market Yard Pvt Ltd, Dist Nashik; Pimpalgaon; Pimpalgaon Baswant; Premium Krushi Utpanna Bazar; Premium Krushi Utpanna Bazar, Nashik; Shivsiddha Govind Producer Company Limited Sanchal; Shivsiddha Govind Producer Company Ltd Sanchalit Khajgi Krush Utpann Bajar, Samati-Nashik; Shivsiddha Govind Produc ... |

## Processing statistics of the latest successful load run

| step | metric | value |
|---|---|---|
| dimensions | dim_commodity_upserted | 148 |
| dimensions | dim_date_inserted | 730 |
| dimensions | dim_grade_inserted | 8 |
| dimensions | dim_market_inserted | 73 |
| dimensions | dim_variety_inserted | 160 |
| extract | files_loaded | 4 |
| extract | files_seen | 4 |
| extract | files_skipped_already_loaded | 0 |
| extract | raw_rows_loaded | 148,493 |
| fact | already_in_warehouse_conflicting | 0 |
| fact | already_in_warehouse_identical | 0 |
| fact | rows_inserted | 143,980 |
| fact | rows_offered | 143,980 |
| integrity | fact_duplicate_grain | 0 |
| integrity | fact_orphan_commodity | 0 |
| integrity | fact_orphan_date | 0 |
| integrity | fact_orphan_grade | 0 |
| integrity | fact_orphan_market | 0 |
| integrity | fact_orphan_raw_row | 0 |
| integrity | fact_orphan_source_file | 0 |
| integrity | fact_orphan_variety | 0 |
| staging | conflict_rows_logged | 840 |
| staging | quarantine_logged | 17 |
| staging | rows_staged | 148,493 |
| transform | commodity_codes_unknown | 0 |
| transform | conflict_groups | 420 |
| transform | conflict_rows_discarded | 420 |
| transform | exact_duplicates_dropped | 4,076 |
| transform | market_names_unmapped | 0 |
| transform | quarantine_reason:min_greater_than_max | 1 |
| transform | quarantine_reason:modal_outside_min_max | 15 |
| transform | quarantine_reason:non_positive_price | 8 |
| transform | quarantined | 17 |
| transform | rows_in | 148,493 |
| transform | rows_kept | 143,980 |

## Interpretation notes

- Warnings are expected for this source: unverified price units, suspected unit outliers, reporting gaps and market renames awaiting review are properties of the published data, not pipeline failures. They are surfaced so analysts can filter them.
- Any `FAIL` indicates a pipeline or integrity defect and should block publication of the dashboard.
