# Power BI setup guide

> **Status:** The report was built in Power BI Desktop on Windows from the CSV exports (Option B) and is
> in [`docs/powerbi/agmarknet_bi.pbix`](powerbi/agmarknet_bi.pbix). All 45 measures were added as
> specified, with two changes: **First/Last Report Date** use `MINX`/`MAXX` over
> `RELATED(dim_date[full_date])`, and **DQ Pass/Warn/Fail** add `+ 0` so they show 0 instead of blank.
> Validated headline values: 143,980 observations, 73 markets, 148 commodities, 58 DQ checks
> (52 pass, 6 warn, 0 fail).
>
> **NEEDS HUMAN VERIFICATION:** the remaining [section 7](#7-validation-against-the-warehouse) checks
> (Avg Modal Price, MoM Change %, Like-for-Like MoM %, Cross-Market CV %, Rolling 7D Avg Modal,
> Seasonal Index) have not been compared against SQL.

## 1. Prerequisites

- Windows 10/11 with **Power BI Desktop** (Microsoft Store or download). Recent versions include the
  Npgsql driver for PostgreSQL. If *Get Data → PostgreSQL* reports a missing provider, install Npgsql
  from its official release page and restart Power BI.
- One data source:
  - **Option A, PostgreSQL:** network access to a PostgreSQL server holding `agmarknet_dw`, or
  - **Option B, CSV:** the export folder produced by `python scripts/export_powerbi.py` (`exports/powerbi/`).

## 2. Option A: connect to PostgreSQL

Postgres.app on the Mac listens on `localhost` only by default. Pick one route:

1. **Copy the database to the Windows PC (recommended).**
   On the Mac: `pg_dump -h localhost -Fc -d agmarknet_dw -f agmarknet_dw.dump`.
   On Windows, with PostgreSQL installed: `createdb agmarknet_dw` and then
   `pg_restore -d agmarknet_dw agmarknet_dw.dump`.
2. **Connect over the LAN to the Mac.** In the Mac's `postgresql.conf`, set
   `listen_addresses = '*'`. In `pg_hba.conf`, add a line for the Windows PC's IP using `scram-sha-256`.
   Create a read-only role:
   `CREATE ROLE bi_reader LOGIN PASSWORD '…'; GRANT USAGE ON SCHEMA dw, analytics TO bi_reader; GRANT SELECT ON ALL TABLES IN SCHEMA dw, analytics TO bi_reader;`
   Then restart Postgres.app. (This changes server settings. Only do it on a trusted network.)

In Power BI Desktop:

1. **Home → Get data → Database → PostgreSQL database**.
2. Server: `localhost:5432` (route 1) or `<mac-ip>:5432` (route 2). Database: `agmarknet_dw`.
3. Data connectivity mode: **Import**. The data is small (about 144k fact rows), and Import gives full DAX
   time intelligence.
4. Credentials: *Database* tab → user and password.
5. In the Navigator, select:
   - `dw.fact_market_prices`, `dw.dim_date`, `dw.dim_market`, `dw.dim_commodity`, `dw.dim_variety`,
     `dw.dim_grade`
   - `analytics.v_market_reporting_coverage`, `analytics.v_market_reporting_gaps`,
     `analytics.v_dq_latest_results`, `analytics.v_kpi_overview`, `analytics.v_dq_quarantine_summary`,
     `analytics.v_dq_conflicts_by_month`
6. **Transform Data**, then rename the queries to drop the schema prefix (`fact_market_prices`,
   `dim_date`, …, `coverage`, `gaps`, `dq_results`, `kpi_overview`, `dq_quarantine`, `dq_conflicts`).
7. In `fact_market_prices`, remove the lineage columns that are not needed for reporting
   (`source_row_number`, `raw_id`, `run_id`, `loaded_at`). Keep `source_file_id` if you want a lineage drill-through.

## 3. Option B: connect to CSV exports

1. On the Mac: `python scripts/export_powerbi.py`, then copy `exports/powerbi/` to the Windows PC.
   `_manifest.txt` lists the row count of every file. Use it to confirm the copy is complete.
2. **Get data → Text/CSV** for each file listed in step 5 of Option A (file names are
   `<schema>__<object>.csv`, e.g. `dw__fact_market_prices.csv`). Alternatively, use **Get data → Folder**
   and expand the binaries.
3. File origin **65001: Unicode (UTF-8)**, delimiter **comma**, *Data type detection: Based on entire dataset*.
4. In Power Query, set types explicitly (CSV has no types):

| Table | Column(s) | Type |
|---|---|---|
| fact_market_prices | `date_key`, `market_id`, `commodity_id`, `variety_id`, `grade_id`, `source_file_id` | Whole number |
| fact_market_prices | `min_price`, `max_price`, `modal_price`, `price_spread` | Fixed decimal number |
| dim_date | `date_key`, `year`, `quarter`, `month`, `iso_week`, `day_of_month`, `day_of_week`, `fiscal_quarter` | Whole number |
| dim_date | `full_date`, `month_start` | Date (dates are ISO `YYYY-MM-DD`; use *Using locale → English (United States)* if detection fails) |
| dim_date | `is_weekend` | True/False |
| dim_market | `first_report_date`, `last_report_date` | Date; `needs_review` True/False |
| dim_commodity | `commodity_code` | Whole number; `is_quintal_comparable` True/False |
| coverage | `month_start` | Date; coverage columns Decimal |

5. Rename the queries as in Option A.

## 4. Model

### 4.1 Relationships (Model view)

All relationships are **many-to-one, single direction (dimension filters fact), active**.

| From (many) | To (one) | Key |
|---|---|---|
| `fact_market_prices[date_key]` | `dim_date[date_key]` | date |
| `fact_market_prices[market_id]` | `dim_market[market_id]` | market |
| `fact_market_prices[commodity_id]` | `dim_commodity[commodity_id]` | commodity |
| `fact_market_prices[variety_id]` | `dim_variety[variety_id]` | variety |
| `fact_market_prices[grade_id]` | `dim_grade[grade_id]` | grade |
| `coverage[market_id]` | `dim_market[market_id]` | market |
| `coverage[month_start]` | `dim_date[full_date]` | date (month starts) |
| `gaps[market_id]` | `dim_market[market_id]` | market |

`dq_results`, `kpi_overview`, `dq_quarantine` and `dq_conflicts` are standalone tables with no relationships.

### 4.2 Table settings

- `dim_date`: **Table tools → Mark as date table → `full_date`**. Sort `month_name` by `month`,
  `month_short` by `month`, and `day_name` by `day_of_week`.
- Hide all key columns (`*_id`, `date_key`) and the fact's price columns from *Report view*. Users should
  only use measures.
- Hierarchies: `dim_market`: State → District → Market (`state`, `district`, `market_name`).
  `dim_date`: Year → Quarter → Month (`year`, `quarter`, `month_name`).
- `dim_commodity[price_unit]`: in every page's *Filters* pane, add a slicer or filter with
  **Require single selection** so that no visual ever mixes units (see 4.4).
- Format price measures as `#,0.00` with the prefix "Rs" and put the unit in visual titles, e.g.
  "Average modal price (Rs/quintal)". Format percentage measures as `0.0%`.

### 4.3 Calculation group (optional)

This model does not need one. Time comparisons are explicit measures below.

### 4.4 Unit-safety convention

Every price measure returns **BLANK unless exactly one commodity is in context**
(`HASONEVALUE(dim_commodity[commodity_id])`). A card with several commodities therefore shows nothing,
instead of a meaningless cross-commodity average. A line chart with commodity on the legend works,
because each series point has one commodity. In addition, the single-select `price_unit` filter keeps
Rs/quintal, Rs/head and unverified commodities apart in tables and rankings.

## 5. DAX measures

Create a table `_Measures` (*Enter data* → one dummy column, then hide the column) and add the measures
below. The display folders match the KPI groups in [KPI_DEFINITIONS.md](KPI_DEFINITIONS.md).
All price measures are **unweighted averages of market reports**, not transaction-weighted prices.

### 5.1 Coverage

```dax
Observations = COUNTROWS ( fact_market_prices )

Reporting Markets = DISTINCTCOUNT ( fact_market_prices[market_id] )

Commodities = DISTINCTCOUNT ( fact_market_prices[commodity_id] )

Varieties = DISTINCTCOUNT ( fact_market_prices[variety_id] )

Reporting Days = DISTINCTCOUNT ( fact_market_prices[date_key] )

First Report Date =
    CALCULATE ( MIN ( dim_date[full_date] ), fact_market_prices )

Last Report Date =
    CALCULATE ( MAX ( dim_date[full_date] ), fact_market_prices )

Non-Quintal Observations =
    CALCULATE ( [Observations], dim_commodity[is_quintal_comparable] = FALSE () )

Markets Pending Name Review =
    CALCULATE ( [Reporting Markets], dim_market[needs_review] = TRUE () )
```

### 5.2 Price level (one commodity in context)

```dax
Single Commodity = HASONEVALUE ( dim_commodity[commodity_id] )

Selected Price Unit =
    IF ( HASONEVALUE ( dim_commodity[price_unit] ), VALUES ( dim_commodity[price_unit] ) )

Avg Modal Price =
    -- Unweighted mean of market reports. BLANK when several commodities are in context.
    IF ( [Single Commodity], AVERAGE ( fact_market_prices[modal_price] ) )

Median Modal Price =
    IF ( [Single Commodity], MEDIAN ( fact_market_prices[modal_price] ) )

Avg Min Price =
    IF ( [Single Commodity], AVERAGE ( fact_market_prices[min_price] ) )

Avg Max Price =
    IF ( [Single Commodity], AVERAGE ( fact_market_prices[max_price] ) )

Highest Reported Price =
    IF ( [Single Commodity], MAX ( fact_market_prices[max_price] ) )

Lowest Reported Price =
    IF ( [Single Commodity], MIN ( fact_market_prices[min_price] ) )

Market-Weighted Avg Modal Price =
    -- Each market counts once: mean of market averages.
    IF (
        [Single Commodity],
        AVERAGEX (
            VALUES ( dim_market[market_id] ),
            CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) )
        )
    )

Market Premium vs All Markets % =
    -- Use with dim_market[market_name] on rows.
    VAR MarketAvg = [Avg Modal Price]
    VAR AllMarkets =
        CALCULATE ( [Market-Weighted Avg Modal Price], ALLSELECTED ( dim_market ) )
    RETURN
        IF ( NOT ISBLANK ( MarketAvg ), DIVIDE ( MarketAvg, AllMarkets ) - 1 )
```

### 5.3 Variation and volatility

```dax
CV of Reports % =
    IF (
        [Single Commodity],
        DIVIDE (
            STDEVX.S ( fact_market_prices, fact_market_prices[modal_price] ),
            AVERAGE ( fact_market_prices[modal_price] )
        )
    )

Cross-Market CV % =
    -- Dispersion of market averages (each market once). Needs at least 2 markets.
    VAR MarketAvgs =
        FILTER (
            ADDCOLUMNS (
                VALUES ( dim_market[market_id] ),
                "@avg", CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) )
            ),
            NOT ISBLANK ( [@avg] )
        )
    RETURN
        IF (
            [Single Commodity] && COUNTROWS ( MarketAvgs ) >= 2,
            DIVIDE ( STDEVX.S ( MarketAvgs, [@avg] ), AVERAGEX ( MarketAvgs, [@avg] ) )
        )

Max/Min Market Ratio =
    VAR MarketAvgs =
        FILTER (
            ADDCOLUMNS (
                VALUES ( dim_market[market_id] ),
                "@avg", CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) )
            ),
            NOT ISBLANK ( [@avg] )
        )
    RETURN
        IF (
            [Single Commodity] && COUNTROWS ( MarketAvgs ) >= 2,
            DIVIDE ( MAXX ( MarketAvgs, [@avg] ), MINX ( MarketAvgs, [@avg] ) )
        )

Avg Within-Report Spread % =
    IF (
        [Single Commodity],
        AVERAGEX (
            fact_market_prices,
            DIVIDE ( fact_market_prices[price_spread], fact_market_prices[modal_price] )
        )
    )
```

Day-to-day log-change volatility (q17) needs ordered row-to-row comparisons within each market series.
That is expensive in DAX, so import it pre-computed instead: run
`sql/analytics/q17_price_volatility.sql` as a native query (*PostgreSQL → Advanced options → SQL
statement*), or load `results/analytics/q17_price_volatility.csv`, and show it as a table.

### 5.4 Change over time

```dax
Avg Modal Price PM =
    CALCULATE ( [Avg Modal Price], DATEADD ( dim_date[full_date], -1, MONTH ) )

MoM Change % =
    -- Simple month-over-month change; affected by markets entering/leaving.
    VAR Cur = [Avg Modal Price]
    VAR Prev = [Avg Modal Price PM]
    RETURN IF ( NOT ISBLANK ( Cur ) && NOT ISBLANK ( Prev ), DIVIDE ( Cur - Prev, Prev ) )

Like-for-Like MoM % =
    -- Only markets that reported the commodity in both months.
    VAR Matched =
        FILTER (
            ADDCOLUMNS (
                VALUES ( dim_market[market_id] ),
                "@cur", CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) ),
                "@prev", CALCULATE (
                    AVERAGE ( fact_market_prices[modal_price] ),
                    DATEADD ( dim_date[full_date], -1, MONTH )
                )
            ),
            NOT ISBLANK ( [@cur] ) && NOT ISBLANK ( [@prev] )
        )
    RETURN
        IF (
            [Single Commodity] && COUNTROWS ( Matched ) > 0,
            DIVIDE ( AVERAGEX ( Matched, [@cur] ), AVERAGEX ( Matched, [@prev] ) ) - 1
        )

Matched Markets (LFL) =
    COUNTROWS (
        FILTER (
            VALUES ( dim_market[market_id] ),
            NOT ISBLANK ( CALCULATE ( COUNTROWS ( fact_market_prices ) ) )
                && NOT ISBLANK (
                    CALCULATE ( COUNTROWS ( fact_market_prices ), DATEADD ( dim_date[full_date], -1, MONTH ) )
                )
        )
    )

Avg Modal Price PY =
    CALCULATE ( [Avg Modal Price], SAMEPERIODLASTYEAR ( dim_date[full_date] ) )

YoY Change % =
    VAR Cur = [Avg Modal Price]
    VAR Prev = [Avg Modal Price PY]
    RETURN IF ( NOT ISBLANK ( Cur ) && NOT ISBLANK ( Prev ), DIVIDE ( Cur - Prev, Prev ) )

Rolling 7D Avg Modal =
    -- Mean of daily all-market averages over the last 7 calendar days (days without reports ignored).
    IF (
        [Single Commodity],
        AVERAGEX (
            DATESINPERIOD ( dim_date[full_date], MAX ( dim_date[full_date] ), -7, DAY ),
            CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) )
        )
    )

Rolling 30D Avg Modal =
    IF (
        [Single Commodity],
        AVERAGEX (
            DATESINPERIOD ( dim_date[full_date], MAX ( dim_date[full_date] ), -30, DAY ),
            CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) )
        )
    )

Calendar-Month Avg =
    -- Average of monthly averages across years for the calendar month(s) in context.
    IF (
        [Single Commodity],
        AVERAGEX ( VALUES ( dim_date[year_month] ), CALCULATE ( AVERAGE ( fact_market_prices[modal_price] ) ) )
    )

Seasonal Index =
    -- 100 = mean of the 12 calendar-month averages. Put dim_date[month_short] on the axis.
    VAR Cur = [Calendar-Month Avg]
    VAR Base =
        CALCULATE (
            AVERAGEX ( VALUES ( dim_date[month] ), [Calendar-Month Avg] ),
            REMOVEFILTERS ( dim_date[month], dim_date[month_short], dim_date[month_name] )
        )
    RETURN IF ( NOT ISBLANK ( Cur ), DIVIDE ( Cur, Base ) * 100 )
```

### 5.5 Completeness and data quality

```dax
Avg Trading-Day Coverage % =
    -- Mean over market-months of reporting days / district trading days (matches the Streamlit KPI).
    DIVIDE ( AVERAGE ( coverage[trading_day_coverage_pct] ), 100 )

Pooled Trading-Day Coverage % =
    -- Ratio of sums (weights busy districts more); shown for comparison.
    DIVIDE ( SUM ( coverage[reporting_days] ), SUM ( coverage[district_trading_days] ) )

Avg Calendar Coverage % = DIVIDE ( AVERAGE ( coverage[calendar_coverage_pct] ), 100 )

Incomplete Market-Months =
    COUNTROWS ( FILTER ( coverage, coverage[reporting_days] = 0 ) )

Reporting Gaps > 14 Days =
    COUNTROWS ( FILTER ( gaps, gaps[gap_days] > 14 ) )

Longest Gap (days) = MAX ( gaps[gap_days] )

DQ Checks = COUNTROWS ( dq_results )
DQ Pass = CALCULATE ( COUNTROWS ( dq_results ), dq_results[status] = "pass" )
DQ Warn = CALCULATE ( COUNTROWS ( dq_results ), dq_results[status] = "warn" )
DQ Fail = CALCULATE ( COUNTROWS ( dq_results ), dq_results[status] = "fail" )

Quarantined Rows = SUM ( dq_quarantine[n_rows] )

Conflict Groups = SUM ( dq_conflicts[conflict_groups] )
```

## 6. Report pages (same structure as the Streamlit dashboard)

Shared on every page: a slicer panel on the left with `dim_market[state]`, `dim_market[district]`,
a `dim_date[full_date]` *Between* slider and `dim_grade[grade_name]`. **Sync slicers** across pages
(View → Sync slicers). Add a footer text box: "Prices are unweighted averages of market price reports
(not transaction-weighted). Source: Agmarknet, data.gov.in."

### Page 1: Overview
- Cards: Observations · Reporting Markets · Commodities · Reporting Days · First/Last Report Date ·
  Avg Trading-Day Coverage % · Non-Quintal Observations · Markets Pending Name Review.
- Stacked column chart: Observations by `dim_date[month_start]` (axis) and `dim_market[state]` (legend).
- Line chart: Reporting Markets by month, legend state.
- Bar chart: Observations by `dim_commodity[commodity_group]` (tooltip: `price_unit`).
- Table: market list (state, district, market_name, needs_review, Observations, Commodities, Reporting Days).

### Page 2: Commodity analysis
- Page filter: `dim_commodity[price_unit]`, single select, default *Rs/quintal*.
- Slicer: `dim_commodity[commodity_name]` (multi-select, at most about 8).
- Line chart: Avg Modal Price (or Median Modal Price via a field parameter) by month, legend commodity.
- Line chart (one commodity): daily axis `dim_date[full_date]` with Avg Modal Price, Rolling 7D Avg Modal
  and Rolling 30D Avg Modal.
- Clustered column: Like-for-Like MoM % by month, legend commodity. Table with MoM Change %,
  Like-for-Like MoM %, Matched Markets (LFL).
- Matrix heatmap: rows commodity, columns `dim_date[month_short]`, value Seasonal Index, with
  conditional formatting as a diverging scale centred on 100.

### Page 3: Geographic analysis
- Page filter: `price_unit` single select. Slicer: one commodity (single select).
- Line chart: Avg Modal Price by month, legend `dim_market[state]`.
- Bar chart: Avg Modal Price by `dim_market[district]` (tooltip: Median Modal Price, Reporting Markets).
- Bar chart: Market Premium vs All Markets % by `market_name`, sorted descending.
- Matrix heatmap: rows `market_name`, columns month, value Avg Modal Price, sequential colour scale.

### Page 4: Price volatility
- Page filter: `price_unit` single select. Slicer: one commodity.
- Line chart: Cross-Market CV % by month. Line chart: Avg Within-Report Spread % by month.
- Box-plot alternative: a scatter chart with month on X, Avg Modal Price on Y and `market_name` in
  *Values/Details* (one dot per market-month).
- Table: day-to-day volatility ranking (imported q17 result), Rs/quintal commodities only.

### Page 5: Data quality
- Cards: DQ Checks · DQ Pass · DQ Warn · DQ Fail · Quarantined Rows · Conflict Groups ·
  Incomplete Market-Months · Reporting Gaps > 14 Days.
- Table: `dq_results` (status with an icon via conditional formatting, check_id, category, description,
  observed_value, expected, details).
- Matrix heatmap: rows `dim_market[market_name]`, columns `coverage[month_start]`, value
  `coverage[trading_day_coverage_pct]`, sequential scale 0–100.
- Table: `gaps` sorted by `gap_days` descending.
- Column chart: `dq_conflicts` by `month_start`, legend `scope`.
- Table: `dim_commodity` with `price_unit`, `unit_confidence`, `is_quintal_comparable`.
- Table: `dim_market` filtered to `needs_review = TRUE` with `raw_names` and `review_candidates`.

## 7. Validation against the warehouse

After building, check that these Power BI results equal the SQL results (all filters cleared):

| Check | Expected (SQL) |
|---|---|
| Observations | `SELECT n_observations FROM analytics.v_kpi_overview` (143,980 for the current load) |
| Reporting Markets / Commodities | 73 / 148 |
| Avg Modal Price for one commodity-month | `analytics.v_monthly_commodity_price.avg_modal_price` |
| MoM Change % | `analytics.v_commodity_mom_change.mom_change_pct` |
| Like-for-Like MoM % | `analytics.v_commodity_mom_like_for_like.panel_mom_change_pct` |
| Cross-Market CV % | `analytics.v_market_price_dispersion.cv_across_markets_pct` |
| Rolling 7D Avg Modal | `analytics.v_commodity_daily_rolling.rolling_7d_avg` |
| Seasonal Index | `analytics.v_seasonal_profile.seasonal_index` |

## 8. Refresh

- PostgreSQL route: *Home → Refresh* after each pipeline run. For Power BI Service, use an on-premises
  data gateway pointing at the PostgreSQL server.
- CSV route: re-run `scripts/export_powerbi.py`, copy the folder to the same path, then *Refresh*.
