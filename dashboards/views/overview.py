import plotly.express as px
import streamlit as st

from common import UNWEIGHTED_NOTE, cached, chart_with_table, filters, style_bars, style_lines

f = filters()
st.title("Overview")
st.caption("Dataset coverage, reporting markets, commodities and summary indicators for the current filters.")

k = cached("kpis", f)
if not k["n_observations"]:
    st.info("No observations match the current filters.")
    st.stop()

c = st.columns(4)
c[0].metric("Price observations", f"{k['n_observations']:,}", help="Fact rows: one per date x market x commodity x variety x grade")
c[1].metric("Reporting markets", f"{k['n_markets']:,}", help="Canonical markets with at least one report")
c[2].metric("Commodities", f"{k['n_commodities']:,}")
c[3].metric("Reporting days", f"{k['n_reporting_days']:,}", help="Distinct arrival dates with any report")
c = st.columns(4)
c[0].metric("Period", f"{k['first_date']:%d %b %Y} – {k['last_date']:%d %b %Y}")
c[1].metric("Avg reporting completeness", f"{k['avg_trading_day_coverage_pct']}%",
            help="Mean over market-months of reporting days / district trading days (days on which any market of the district reported)")
c[2].metric("Non-Rs/quintal observations", f"{k['n_non_quintal_obs']:,}",
            help="Livestock (Rs/head) and unverified-unit commodities; excluded from Rs/quintal comparisons")
c[3].metric("Markets pending name review", f"{k['n_markets_review']:,}",
            help="Possible renames left unmerged until reviewed (data/reference/market_aliases.csv)")

st.subheader("Observations per month")
act = cached("monthly_activity", f)
fig = px.bar(act, x="month_start", y="n_observations", color="state",
             labels={"month_start": "Month", "n_observations": "Observations", "state": "State"})
chart_with_table(style_bars(fig), act, "obs_month")

left, right = st.columns(2)
with left:
    st.subheader("Reporting markets per month")
    fig = px.line(act, x="month_start", y="n_markets", color="state", markers=True,
                  labels={"month_start": "Month", "n_markets": "Markets reporting", "state": "State"})
    chart_with_table(style_lines(fig, y_title="Markets reporting"), act[["month_start", "state", "n_markets"]], "mkts_month")
with right:
    st.subheader("Observations by commodity group")
    grp = cached("group_summary", f)
    fig = px.bar(grp.sort_values("n_observations"), x="n_observations", y="commodity_group", orientation="h",
                 color_discrete_sequence=["#2a78d6"], hover_data=["price_unit", "n_commodities"],
                 labels={"n_observations": "Observations", "commodity_group": ""})
    chart_with_table(style_bars(fig), grp, "groups")

st.subheader("Markets")
st.dataframe(cached("market_summary", f), width="stretch", hide_index=True,
             column_config={"needs_review": st.column_config.CheckboxColumn("Name review pending")})
st.subheader("Most-reported commodities")
st.dataframe(cached("commodity_table", f).head(25), width="stretch", hide_index=True)
st.info(UNWEIGHTED_NOTE)
