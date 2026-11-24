"""Analytical views and queries return the expected values derived (in comments) from the synthetic data."""
from decimal import Decimal

import pytest

from agmarknet_dw.analytics import query_files, run_query
from conftest import requires_db, scalar

pytestmark = requires_db

TOMATO = "commodity_name = 'Tomato'"


def test_monthly_average_is_unweighted_mean_of_reports(loaded_db):
    e = loaded_db["engine"]
    jan = scalar(e, f"SELECT avg_modal_price FROM analytics.v_monthly_commodity_price WHERE {TOMATO} AND year_month = '2025-01'")
    assert jan == Decimal("1333.33")                 # (1000 + 1600 + 1400) / 3
    assert scalar(e, f"SELECT n_markets FROM analytics.v_monthly_commodity_price WHERE {TOMATO} AND year_month = '2025-01'") == 2
    assert scalar(e, f"SELECT avg_modal_price FROM analytics.v_monthly_commodity_price WHERE {TOMATO} AND year_month = '2025-02'") == 1500


def test_month_over_month(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, f"SELECT mom_change_pct FROM analytics.v_commodity_mom_change WHERE {TOMATO} AND year_month = '2025-02'") \
        == Decimal("12.50")                          # 1500 / 1333.33 - 1
    assert scalar(e, f"SELECT prev_avg_modal_price FROM analytics.v_commodity_mom_change WHERE {TOMATO} AND year_month = '2025-01'") is None


def test_like_for_like_month_over_month(loaded_db):
    e = loaded_db["engine"]
    row = f"SELECT matched_markets || '|' || panel_mom_change_pct FROM analytics.v_commodity_mom_like_for_like WHERE {TOMATO}"
    assert scalar(e, row) == "2|11.11"               # Alpha Jan 1300, Beta 1400 -> 1350; Feb 1500


def test_rolling_averages(loaded_db):
    e = loaded_db["engine"]
    q = f"SELECT rolling_7d_avg FROM analytics.v_commodity_daily_rolling WHERE {TOMATO} AND full_date = :d"
    assert scalar(e, q, d="2025-01-01") == 1200      # (1000 + 1400) / 2
    assert scalar(e, q, d="2025-01-02") == 1400      # mean of daily 1200 and 1600
    assert scalar(e, q, d="2025-02-03") == 1500      # January outside the 7-day window


def test_dispersion_across_markets(loaded_db):
    e = loaded_db["engine"]
    q = f"SELECT cv_across_markets_pct FROM analytics.v_market_price_dispersion WHERE {TOMATO} AND year_month = :m"
    assert scalar(e, q, m="2025-01") == Decimal("5.24")   # sd(1300, 1400) = 70.71 / 1350
    assert scalar(e, q, m="2025-02") == 0


def test_reporting_coverage(loaded_db):
    e = loaded_db["engine"]
    row = scalar(e, """SELECT reporting_days || '|' || district_trading_days || '|' || trading_day_coverage_pct
                       FROM analytics.v_market_reporting_coverage WHERE market_name = 'Alpha' AND year_month = '2025-01'""")
    assert row == "2|4|50.0"                          # North traded on 1, 2, 10, 15 Jan


def test_kpi_overview(loaded_db):
    e = loaded_db["engine"]
    row = scalar(e, """SELECT n_observations || '|' || n_reporting_markets || '|' || n_commodities || '|'
                       || observations_non_quintal || '|' || quarantined_rows FROM analytics.v_kpi_overview""")
    assert row == "16|5|4|1|6"


def test_units_never_mixed_in_monthly_view(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, """SELECT count(*) FROM (SELECT commodity_id, month_start FROM analytics.v_monthly_commodity_price
                        GROUP BY 1, 2 HAVING count(DISTINCT price_unit) > 1) x""") == 0


def test_price_extremes(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, f"SELECT price FROM analytics.v_price_extremes WHERE {TOMATO} AND extreme_type = 'highest_max_price'") == 1700
    assert scalar(e, f"SELECT price FROM analytics.v_price_extremes WHERE {TOMATO} AND extreme_type = 'lowest_min_price'") == 900


@pytest.mark.parametrize("path", query_files(), ids=lambda p: p.stem)
def test_every_analytical_query_runs(loaded_db, path):
    df = run_query(loaded_db["engine"], path)
    assert df.columns.size > 0


def test_at_least_15_queries():
    assert len(query_files()) >= 15
