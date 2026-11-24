import plotly.express as px
import streamlit as st

from common import (UNWEIGHTED_NOTE, DIVERGING, cached, chart_with_table, commodity_label, filters,
                    style_lines, unit_picker)

f = filters()
st.title("Commodity analysis")
st.caption("Price trends and commodity comparisons. " + UNWEIGHTED_NOTE)

opts = cached("commodity_options", f)
if opts.empty:
    st.info("No observations match the current filters.")
    st.stop()
unit, pool = unit_picker(opts, "commodity")
labels = {commodity_label(r): int(r.commodity_id) for r in pool.itertuples()}
default = [l for l in labels if l.split(" (")[0] in ("Onion", "Tomato", "Potato")] or list(labels)[:3]
chosen = st.multiselect("Commodities (up to 8)", list(labels), default=default, max_selections=8)
if not chosen:
    st.info("Select at least one commodity.")
    st.stop()
ids = tuple(labels[c] for c in chosen)
stat = st.radio("Monthly statistic", ["Average modal price", "Median modal price"], horizontal=True)
col = "avg_modal_price" if stat.startswith("Average") else "median_modal_price"

st.subheader(f"Monthly {stat.lower()} ({unit})")
m = cached("monthly_prices", ids, f)
fig = px.line(m, x="month_start", y=col, color="commodity_name", markers=True,
              hover_data=["n_markets", "n_observations"],
              labels={"month_start": "Month", col: f"{stat} ({unit})", "commodity_name": "Commodity"})
chart_with_table(style_lines(fig, unit), m, "monthly")

st.subheader("Daily price with rolling averages")
one = st.selectbox("Commodity", chosen, key="daily_commodity")
d = cached("daily_rolling", labels[one], f)
long = d.melt(id_vars=["arrival_date", "n_markets"], value_vars=["avg_modal_price", "rolling_7d_avg", "rolling_30d_avg"],
              var_name="series", value_name="price")
long["series"] = long["series"].map({"avg_modal_price": "Daily average", "rolling_7d_avg": "7-day rolling",
                                     "rolling_30d_avg": "30-day rolling"})
fig = px.line(long, x="arrival_date", y="price", color="series",
              labels={"arrival_date": "Arrival date", "price": f"Modal price ({unit})", "series": ""})
fig.update_traces(opacity=0.45, selector=dict(name="Daily average"))
chart_with_table(style_lines(fig, unit), d, "daily",
                 "Rolling windows are calendar windows (7 / 30 days); each reporting day counts equally.")

st.subheader("Month-over-month change")
mom = cached("mom_changes", ids, f)
st.caption("**Simple** MoM compares all-market averages and is affected by markets entering or leaving. "
           "**Like-for-like** MoM compares only markets that reported the commodity in both months.")
fig = px.bar(mom.dropna(subset=["mom_change_pct"]), x="month_start", y="like_for_like_mom_pct", color="commodity_name",
             barmode="group", labels={"month_start": "Month", "like_for_like_mom_pct": "Like-for-like MoM change (%)",
                                      "commodity_name": "Commodity"})
fig.update_traces(marker_line_width=0)
fig.update_layout(hovermode="closest")
chart_with_table(fig, mom, "mom")

st.subheader("Seasonal profile")
s = cached("seasonal_profile", ids)
if not s.empty:
    piv = s.pivot(index="commodity_name", columns="month_short", values="seasonal_index")
    piv = piv[[m for m in ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] if m in piv]]
    fig = px.imshow(piv, color_continuous_scale=DIVERGING, color_continuous_midpoint=100, aspect="auto",
                    text_auto=".0f", labels={"color": "Index", "x": "", "y": ""})
    chart_with_table(fig, s, "seasonal",
                     "Index 100 = the commodity's mean of calendar-month averages (all markets, unfiltered). "
                     "Nov–Dec rest on one year of data only (2025).")
