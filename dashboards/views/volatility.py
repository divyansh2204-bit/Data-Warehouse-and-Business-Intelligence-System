import plotly.express as px
import streamlit as st

from common import UNWEIGHTED_NOTE, cached, chart_with_table, commodity_label, filters, style_bars, style_lines, unit_picker

f = filters()
st.title("Price volatility")
st.caption("Variation over time and across markets. " + UNWEIGHTED_NOTE)

opts = cached("commodity_options", f)
if opts.empty:
    st.info("No observations match the current filters.")
    st.stop()
unit, pool = unit_picker(opts, "vol")
labels = {commodity_label(r): int(r.commodity_id) for r in pool.itertuples()}
default = next((i for i, l in enumerate(labels) if l.startswith("Tomato (")), 0)
choice = st.selectbox("Commodity", list(labels), index=default)
cid = labels[choice]

disp = cached("dispersion_over_time", cid, f)
left, right = st.columns(2)
with left:
    st.subheader("Dispersion across markets")
    fig = px.line(disp, x="month_start", y="cv_across_markets_pct", markers=True, hover_data=["n_markets"],
                  labels={"month_start": "Month", "cv_across_markets_pct": "Coefficient of variation across markets (%)"})
    chart_with_table(style_lines(fig, y_title="CV across markets (%)"), disp, "cv",
                     "CV = standard deviation of market monthly means / their mean. Needs ≥ 2 markets.")
with right:
    st.subheader("Within-report price spread")
    fig = px.line(disp, x="month_start", y="avg_within_report_spread_pct", markers=True,
                  labels={"month_start": "Month", "avg_within_report_spread_pct": "(Max − Min) / Modal (%)"})
    chart_with_table(style_lines(fig, y_title="(Max − Min) / Modal (%)"), disp, "spread",
                     "Average of (max price − min price) / modal price over reports in the month.")

st.subheader("Distribution of market monthly averages")
dist = cached("market_month_distribution", cid, f)
fig = px.box(dist, x="month_start", y="avg_modal_price", points="outliers", hover_data=["market_name"],
             color_discrete_sequence=["#2a78d6"],
             labels={"month_start": "Month", "avg_modal_price": f"Market average modal price ({unit})"})
fig.update_layout(hovermode="closest")
chart_with_table(fig, dist, "box")

st.subheader("Day-to-day volatility ranking (Rs/quintal commodities)")
min_changes = st.slider("Minimum number of day-to-day changes", 50, 2000, 300, step=50)
vr = cached("volatility_ranking", f, min_changes)
if vr.empty:
    st.info("Not enough consecutive reports under the current filters.")
else:
    top = vr.head(25)
    fig = px.bar(top.sort_values("daily_volatility_pct"), x="daily_volatility_pct", y="commodity_name", orientation="h",
                 color_discrete_sequence=["#2a78d6"], height=max(350, 22 * len(top)),
                 hover_data=["n_changes", "n_markets", "mean_abs_daily_change_pct"],
                 labels={"daily_volatility_pct": "Std. dev. of daily log price change (%)", "commodity_name": ""})
    chart_with_table(style_bars(fig), vr, "volrank",
                     "Computed within each market's own series between reports ≤ 7 days apart, then pooled per commodity.")
