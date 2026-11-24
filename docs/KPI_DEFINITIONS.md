# KPI definitions

> **Aggregation principle.** Every price KPI is an **unweighted average of market price reports**:
> each fact row (one market's report for one date × commodity × variety × grade) counts once. These are
> **not transaction-weighted prices**. The source has no traded quantities, so no volume-weighted price,
> sales, revenue, traded volume or market share can be derived, and none is reported.
>
> **Unit rule.** Price KPIs are computed **within one commodity** (and so within one `price_unit`).
> Prices are never averaged or compared across commodities with different units (`Rs/quintal`,
> `Rs/head`, `Unverified`). Cross-commodity comparisons (rankings, volatility tables) use only
> `is_quintal_comparable = true` commodities, and compare unit-free ratios (%), not price levels.

Notation: *r* = a fact row (price report); *M* = set of reports in the filter context.

## Coverage KPIs

| KPI | Formula | Aggregation rule | Where |
|---|---|---|---|
| Number of observations | `COUNT(r ∈ M)` | Additive | `v_kpi_overview.n_observations`, dashboard Overview |
| Number of reporting markets | `COUNT(DISTINCT market_id)` over M | Distinct count, not additive across periods | `n_reporting_markets` |
| Number of commodities | `COUNT(DISTINCT commodity_id)` over M | Distinct count | `n_commodities` |
| Reporting days | `COUNT(DISTINCT date_key)` over M | Distinct count | `n_reporting_days` |
| Markets in active span (month) | markets whose first–last report months include the month | Count | `v_monthly_coverage_summary` |

## Price level KPIs (one commodity)

| KPI | Formula | Notes |
|---|---|---|
| Average modal price | `AVG(modal_price)` over M | Unweighted mean of reports. Markets that report more often or for more varieties/grades weigh more |
| Median modal price | `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY modal_price)` | Robust to outliers |
| Highest reported price | `MAX(max_price)` | With market and date in `v_price_extremes` |
| Lowest reported price | `MIN(min_price)` | Same |
| Market average | `AVG(modal_price)` per market | Basis for market comparisons |
| Market premium vs all markets | `market_avg / AVG(market_avg over markets) − 1` | Each market weighs equally in the reference mean (`v_market_relative_price`) |
| State average | `AVG(modal_price)` per state | Report-weighted within the state |

## Variation and volatility KPIs

| KPI | Formula | Notes |
|---|---|---|
| Coefficient of variation (reports) | `STDDEV_SAMP(modal) / AVG(modal) × 100` | Within a commodity-month across all reports (`v_monthly_commodity_price.cv_modal_pct`) |
| Cross-market dispersion (CV) | `STDDEV_SAMP(market_monthly_avg) / AVG(market_monthly_avg) × 100` | One value per market per month first, so busy markets do not dominate (`v_market_price_dispersion`). Needs ≥ 2 markets |
| Max/min market ratio | `MAX(market_avg) / MIN(market_avg)` | Same view |
| IQR across markets | `P75 − P25` of market monthly means | Same view |
| Within-report spread % | `AVG((max_price − min_price) / modal_price) × 100` | Intra-day price range at a market |
| Day-to-day volatility | `STDDEV_SAMP(LN(modal_t / modal_{t−1})) × 100` | Within each market × commodity series, consecutive reports ≤ 7 days apart, pooled per commodity (q17, Price volatility page) |

## Change KPIs

| KPI | Formula | Notes |
|---|---|---|
| Month-over-month change (simple) | `avg_m / avg_{m−1} − 1` | Calendar-consecutive months only (gap → NULL). **Composition-sensitive**: markets entering or leaving shift it (`v_commodity_mom_change`) |
| Month-over-month change (like-for-like) | `AVG(market_avg_m) / AVG(market_avg_{m−1}) − 1` over markets reporting in **both** months | Removes composition effects (`v_commodity_mom_like_for_like`). The difference from the simple MoM is shown as `composition_effect_pct_points` in q08 |
| Year-over-year change | `avg_year / avg_{year−1} − 1` on calendar months present in both years | q15 (Jan–Oct for the current data) |
| Rolling averages | Mean of daily all-market averages over the last 7 / 30 calendar days (`RANGE` window) | Each reporting day counts once (`v_commodity_daily_rolling`) |
| 3-month moving average | Mean of the last 3 monthly averages (`ROWS 2 PRECEDING`) | q04 |
| Seasonal index | `calendar_month_avg / mean(calendar_month_avgs) × 100` | Calendar-month averages are themselves means over years. Nov–Dec rest on one year in the current data |

## Data completeness KPIs

| KPI | Formula | Notes |
|---|---|---|
| Calendar coverage | `reporting_days / days_in_month` | Per market × month, inside the market's active span |
| Trading-day coverage (**reporting completeness**) | `reporting_days / district_trading_days` where `district_trading_days` = days on which **any** market of the same district reported | Accounts for market holidays; the main completeness KPI (`v_market_reporting_coverage`). Dashboard KPI = mean over market-months |
| Incomplete period | Market-month with 0 reports inside the market's active span | DQ check `COV_EMPTY_MARKET_MONTHS` |
| Reporting gap | Consecutive reporting dates of a market more than N days apart (N = 7 in the view, 14 in DQ) | `v_market_reporting_gaps` |
| Series completeness | `months_reported / months_in_span` per market × commodity | `v_series_completeness` |
| Monthly row-count change | `n_obs_m / n_obs_{m−1} − 1` | Warn above 50% (config) |

## Data-quality KPIs

| KPI | Definition |
|---|---|
| Quarantined rows | Rows failing validation (by reason) |
| Exact duplicates dropped | Rows identical to an earlier row at grain + prices |
| Conflict groups | Grain collisions with different prices |
| Non-quintal observations | Fact rows whose commodity is `Rs/head` or `Unverified` |
| Markets pending review | Canonical markets with an unmerged possible rename |
| DQ pass / warn / fail | Latest `audit.dq_run` |

## Why unweighted, and its limits

Each Agmarknet row is a market's *report* of min, max and modal (most frequent) prices for the day.
A true average transaction price would need quantities at each price level, and those are not in this
dataset. Unweighted report averages are a sound way to describe what markets reported, but:

- markets that report more varieties or grades of a commodity contribute more rows. Use the median, the
  cross-market (market-weighted) views, or a variety/grade filter when this matters.
- simple period-to-period changes mix price movement with changes in which markets reported. Use the
  like-for-like MoM for price movement.
