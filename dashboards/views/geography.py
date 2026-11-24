import plotly.express as px
import streamlit as st

from common import SEQUENTIAL, UNWEIGHTED_NOTE, cached, chart_with_table, commodity_label, filters, style_bars, style_lines, unit_picker

f = filters()
st.title("Geographic analysis")
st.caption("State, district and market comparisons for one commodity at a time. " + UNWEIGHTED_NOTE)

opts = cached("commodity_options", f)
if opts.empty:
    st.info("No observations match the current filters.")
    st.stop()
unit, pool = unit_picker(opts, "geo")
labels = {commodity_label(r): int(r.commodity_id) for r in pool.itertuples()}
default = next((i for i, l in enumerate(labels) if l.startswith("Onion (")), 0)
choice = st.selectbox("Commodity", list(labels), index=default)
cid = labels[choice]
name = choice.rsplit(" (", 1)[0]

left, right = st.columns(2)
with left:
    st.subheader("State comparison by month")
    sm = cached("state_monthly", cid, f)
    fig = px.line(sm, x="month_start", y="avg_modal_price", color="state", markers=True,
                  hover_data=["n_markets", "n_observations"],
                  labels={"month_start": "Month", "avg_modal_price": f"Average modal price ({unit})", "state": "State"})
    chart_with_table(style_lines(fig, unit), sm, "state")
with right:
    st.subheader("District comparison")
    dc = cached("district_comparison", cid, f)
    fig = px.bar(dc.sort_values("avg_modal_price"), x="avg_modal_price", y="district", orientation="h",
                 color="state", hover_data=["n_markets", "n_observations", "median_modal_price"],
                 labels={"avg_modal_price": f"Average modal price ({unit})", "district": "", "state": "State"})
    chart_with_table(style_bars(fig), dc, "district")

st.subheader(f"Market ranking — {name}")
min_obs = st.slider("Minimum observations per market", 1, 100, 10)
mr = cached("market_ranking", cid, f, min_obs)
if mr.empty:
    st.info("No market meets the minimum-observation threshold.")
else:
    fig = px.bar(mr.sort_values("premium_vs_market_mean_pct"), x="premium_vs_market_mean_pct", y="market_name",
                 orientation="h", color="state", height=max(350, 22 * len(mr)),
                 hover_data=["avg_modal_price", "n_observations", "district"],
                 labels={"premium_vs_market_mean_pct": "Premium vs mean of market averages (%)", "market_name": "",
                         "state": "State"})
    chart_with_table(style_bars(fig), mr, "ranking",
                     "Premium = market's average modal price relative to the unweighted mean of all shown markets.")

st.subheader("Market × month average modal price")
mm = cached("market_month_matrix", cid, f)
if not mm.empty:
    piv = mm.pivot_table(index="market_name", columns="month_start", values="avg_modal_price")
    piv.columns = [c.strftime("%Y-%m") for c in piv.columns]
    fig = px.imshow(piv, color_continuous_scale=SEQUENTIAL, aspect="auto",
                    labels={"color": f"Rs ({unit.split('/')[-1]})", "x": "", "y": ""}, height=max(350, 20 * len(piv)))
    chart_with_table(fig, mm, "matrix", "Blank cells: the market did not report this commodity in that month.")
