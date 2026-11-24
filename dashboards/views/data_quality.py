import plotly.express as px
import streamlit as st

from common import SEQUENTIAL, STATUS, cached, chart_with_table, filters, style_bars

f = filters()
st.title("Data quality")
st.caption("Check results, missing observations, incomplete periods, reporting gaps and load lineage.")

dq = cached("dq_results")
if dq.empty:
    st.warning("No data-quality run found. Run `python scripts/run_quality.py`.")
else:
    c = st.columns(4)
    c[0].metric("Checks", len(dq))
    c[1].metric("Pass", int((dq.status == "pass").sum()))
    c[2].metric("Warn", int((dq.status == "warn").sum()))
    c[3].metric("Fail", int((dq.status == "fail").sum()))
    st.caption(f"Last checked {dq['checked_at'].max():%d %b %Y %H:%M}. Warnings describe properties of the "
               "published source data; any failure indicates a pipeline defect.")
    show = dq.assign(status=dq["status"].map(STATUS)).drop(columns=["checked_at"])
    st.dataframe(show, width="stretch", hide_index=True)

tabs = st.tabs(["Reporting completeness", "Reporting gaps", "Duplicates & conflicts", "Quarantine",
                "Units", "Market names", "Load lineage"])

with tabs[0]:
    cov = cached("coverage_matrix", f)
    if cov.empty:
        st.info("No coverage data for the filters.")
    else:
        cov = cov.assign(label=cov["market_name"] + " · " + cov["district"])
        piv = cov.pivot_table(index="label", columns="month_start", values="trading_day_coverage_pct")
        piv.columns = [c.strftime("%Y-%m") for c in piv.columns]
        fig = px.imshow(piv, color_continuous_scale=SEQUENTIAL, zmin=0, zmax=100, aspect="auto",
                        labels={"color": "Coverage %", "x": "", "y": ""}, height=max(400, 18 * len(piv)))
        chart_with_table(fig, cov.drop(columns="label"), "coverage",
                         "Coverage = reporting days / district trading days, within each market's active span. "
                         "0 = an incomplete period (no reports that month); blank = outside the market's span.")

with tabs[1]:
    gap = st.slider("Minimum gap (days)", 8, 120, 14)
    g = cached("reporting_gaps", f, gap)
    st.metric("Gaps found", len(g))
    st.dataframe(g, width="stretch", hide_index=True)

with tabs[2]:
    cm = cached("conflicts_by_month")
    fig = px.bar(cm, x="month_start", y="conflict_groups", color="scope",
                 labels={"month_start": "Arrival month", "conflict_groups": "Conflicting duplicate groups", "scope": "Scope"})
    chart_with_table(style_bars(fig), cm, "conflicts",
                     "Same date, market, commodity, variety and grade reported with different prices. "
                     "The first occurrence is kept; every row is logged in audit.price_conflicts.")
    disp = cached("disposition_summary")
    st.markdown("**Row disposition by source file** (every raw row has exactly one outcome)")
    st.dataframe(disp.pivot_table(index="file_name", columns="disposition", values="n_rows", fill_value=0),
                 width="stretch")
    st.markdown("**Conflict examples**")
    st.dataframe(cached("conflict_examples", 200), width="stretch", hide_index=True)

with tabs[3]:
    qr = cached("quarantine_rows")
    st.metric("Quarantined rows", len(qr))
    st.dataframe(qr, width="stretch", hide_index=True)

with tabs[4]:
    st.markdown("Prices have **no unit column** in the source. Units are inferred per commodity "
                "(`data/reference/commodity_reference.csv`, NEEDS HUMAN VERIFICATION). Only `Rs/quintal` "
                "commodities are compared with each other.")
    st.dataframe(cached("unit_classification"), width="stretch", hide_index=True)
    so = cached("scale_outliers")
    st.markdown(f"**Suspected scale outliers** (modal price > 20× above or below the commodity median): {len(so):,} rows")
    st.dataframe(so.groupby(["commodity_name", "price_unit"]).size().rename("rows").reset_index()
                 .sort_values("rows", ascending=False), width="stretch", hide_index=True)

with tabs[5]:
    st.markdown("Markets with a possible rename that was **left unmerged pending review**. To merge, edit "
                "`data/reference/market_aliases.csv` (set `canonical_name`, `rule=manual`) and run "
                "`python scripts/run_pipeline.py --rebuild`.")
    st.dataframe(cached("market_review"), width="stretch", hide_index=True)

with tabs[6]:
    st.dataframe(cached("load_history"), width="stretch", hide_index=True)
