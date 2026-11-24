"""Agmarknet Price Warehouse — Streamlit BI dashboard.

Run:  streamlit run dashboards/app.py
"""
from __future__ import annotations


import streamlit as st

st.set_page_config(page_title="Agmarknet Price Warehouse", page_icon="📊", layout="wide")

from common import cached, q  # noqa: E402

opts = cached("filter_options")
geo = opts["geo"]

with st.sidebar:
    st.markdown("### Filters")
    states = st.multiselect("State", sorted(geo["state"].unique()), placeholder="All states")
    district_pool = geo[geo["state"].isin(states)] if states else geo
    districts = st.multiselect("District", sorted(district_pool["district"].unique()), placeholder="All districts")
    first, last = opts["first_date"], opts["last_date"]
    period = st.date_input("Arrival date range", value=(first, last), min_value=first, max_value=last,
                           format="DD/MM/YYYY")
    start, end = (period if isinstance(period, tuple) and len(period) == 2 else (first, last))
    grades = st.multiselect("Grade", opts["grades"], placeholder="All grades")
    st.session_state["filters"] = q.Filters(tuple(states), tuple(districts), start, end, tuple(grades))
    st.divider()
    st.caption("Source: Agmarknet variety-wise daily market prices (data.gov.in), "
               f"{first:%d %b %Y} – {last:%d %b %Y}. Prices in Rs per unit shown on each chart; "
               "averages are unweighted means of market reports.")

pages = [
    st.Page("views/overview.py", title="Overview", icon="🏠", default=True),
    st.Page("views/commodity.py", title="Commodity analysis", icon="🧺"),
    st.Page("views/geography.py", title="Geographic analysis", icon="🗺️"),
    st.Page("views/volatility.py", title="Price volatility", icon="📈"),
    st.Page("views/data_quality.py", title="Data quality", icon="🧪"),
]
st.navigation(pages).run()
