"""Dashboard data queries and a headless run of every Streamlit page against the test DB."""
from datetime import date
from pathlib import Path

import pytest

from agmarknet_dw import dashboard_queries as q
from conftest import TEST_DB, requires_db

pytestmark = requires_db
APP = Path(__file__).resolve().parents[1] / "dashboards" / "app.py"


def _ids(e, *names):
    opts = q.commodity_options(e)
    return [int(opts.loc[opts.commodity_name == n, "commodity_id"].iloc[0]) for n in names]


def test_filters_build_predicates():
    w, p = q.Filters(states=("A",), start=date(2025, 1, 1), grades=("FAQ",)).where()
    assert "o.state = ANY(:f_states)" in w and "o.grade_name = ANY(:f_grades)" in w and p["f_start"] == date(2025, 1, 1)
    assert q.Filters().where() == ("TRUE", {})


def test_kpis_and_filters(loaded_db):
    e = loaded_db["engine"]
    assert q.kpis(e)["n_observations"] == 16
    south = q.kpis(e, q.Filters(districts=("South",)))
    assert south["n_markets"] == 1 and south["n_observations"] == 5   # Beta: Tomato x2, Onion x2, Cow
    jan = q.kpis(e, q.Filters(start=date(2025, 1, 1), end=date(2025, 1, 31)))
    assert jan["last_date"] <= date(2025, 1, 31)


def test_commodity_queries(loaded_db):
    e = loaded_db["engine"]
    (tomato,) = _ids(e, "Tomato")
    m = q.monthly_prices(e, [tomato])
    assert m["avg_modal_price"].tolist() == [1333.33, 1500.0]
    assert m["price_unit"].unique().tolist() == ["Rs/quintal"]
    mom = q.mom_changes(e, [tomato])
    assert mom.loc[mom.month_start == date(2025, 2, 1), "like_for_like_mom_pct"].item() == 11.11
    d = q.daily_rolling(e, tomato)
    assert d.loc[d.arrival_date == date(2025, 1, 2), "rolling_7d_avg"].item() == 1400
    assert not q.seasonal_profile(e, [tomato]).empty


def test_geography_and_volatility_queries(loaded_db):
    e = loaded_db["engine"]
    (tomato,) = _ids(e, "Tomato")
    r = q.market_ranking(e, tomato, q.Filters(), 1)
    assert set(r.market_name) == {"Alpha", "Beta"}
    assert abs(r["premium_vs_market_mean_pct"].sum()) < 0.2
    assert set(q.state_monthly(e, tomato).state) == {"Testland"}
    assert len(q.district_comparison(e, tomato)) == 2
    disp = q.dispersion_over_time(e, tomato)
    assert disp.loc[disp.month_start == date(2025, 1, 1), "cv_across_markets_pct"].item() == 5.24
    assert {"market_name", "avg_modal_price"} <= set(q.market_month_matrix(e, tomato).columns)
    assert not q.market_month_distribution(e, tomato).empty
    assert {"daily_volatility_pct"} <= set(q.volatility_ranking(e, q.Filters(), 1).columns)


def test_unit_options_flag_livestock(loaded_db):
    opts = q.commodity_options(loaded_db["engine"]).set_index("commodity_name")
    assert opts.loc["Cow", "price_unit"] == "Rs/head" and not opts.loc["Cow", "is_quintal_comparable"]


def test_data_quality_queries(loaded_db):
    e = loaded_db["engine"]
    assert len(q.quarantine_rows(e)) == 6
    assert len(q.conflict_examples(e)) == 2
    assert set(q.market_review(e).market_name) == {"Omega", "Omegaa"}
    assert len(q.coverage_matrix(e)) > 0
    assert len(q.load_history(e)) >= 1
    assert q.disposition_summary(e)["n_rows"].sum() == 24
    assert len(q.unit_classification(e)) == 4
    q.dq_results(e), q.conflicts_by_month(e), q.reporting_gaps(e, q.Filters(), 8), q.scale_outliers(e)


@pytest.mark.parametrize("page", ["views/overview.py", "views/commodity.py", "views/geography.py",
                                  "views/volatility.py", "views/data_quality.py"])
def test_dashboard_pages_render(loaded_db, monkeypatch, page):
    from streamlit.testing.v1 import AppTest
    import streamlit as st
    monkeypatch.setenv("DW_DATABASE", TEST_DB)
    st.cache_resource.clear()
    st.cache_data.clear()
    at = AppTest.from_file(str(APP), default_timeout=120)
    at.run()
    at.switch_page(page).run()
    assert not at.exception, [x.value for x in at.exception]
    assert at.title
