"""Shared dashboard helpers: engine, cached queries, filters, chart styling."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agmarknet_dw import dashboard_queries as q  # noqa: E402
from agmarknet_dw.db import get_engine  # noqa: E402

# Validated categorical palette (fixed order, never cycled) + text tokens.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
TEXT_PRIMARY, TEXT_SECONDARY, GRID = "#0b0b0b", "#52514e", "#e6e5e0"
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
DIVERGING = ["#c0461a", "#eb6834", "#f4b393", "#e9e8e4", "#9ec5f4", "#3987e5", "#184f95"]
STATUS = {"pass": "✅ pass", "warn": "⚠️ warn", "fail": "❌ fail"}

UNWEIGHTED_NOTE = ("Prices are **unweighted averages of market price reports** (each report counts once). "
                   "They are not transaction- or arrival-weighted prices: the source contains no traded quantities.")

pio.templates["agmarknet"] = go.layout.Template(layout=dict(
    colorway=SERIES,
    font=dict(family="Inter, -apple-system, Segoe UI, sans-serif", size=13, color=TEXT_PRIMARY),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    xaxis=dict(gridcolor=GRID, linecolor=GRID, zeroline=False, tickfont=dict(color=TEXT_SECONDARY)),
    yaxis=dict(gridcolor=GRID, linecolor=GRID, zeroline=False, tickfont=dict(color=TEXT_SECONDARY)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
    margin=dict(l=10, r=10, t=40, b=10), hovermode="x unified", hoverlabel=dict(bgcolor="white"),
))
pio.templates.default = "plotly_white+agmarknet"


@st.cache_resource
def engine():
    return get_engine()


@st.cache_data(ttl=600, show_spinner=False)
def cached(name: str, *args):
    """Run dashboard_queries.<name>(engine, *args) with caching (args must be hashable)."""
    return getattr(q, name)(engine(), *args)


def filters() -> q.Filters:
    return st.session_state.get("filters", q.Filters())


def style_lines(fig, unit: str | None = None, y_title: str | None = None):
    fig.update_traces(line=dict(width=2), marker=dict(size=8), selector=dict(type="scatter"))
    if y_title or unit:
        fig.update_yaxes(title_text=y_title or f"Price ({unit})")
    fig.update_xaxes(title_text="")
    return fig


def style_bars(fig):
    fig.update_traces(marker_line_width=0, selector=dict(type="bar"))
    fig.update_layout(bargap=0.25, hovermode="closest")
    return fig


def chart_with_table(fig, data: pd.DataFrame, key: str, caption: str | None = None):
    """Chart plus a table view of the same data (accessibility + exact values)."""
    st.plotly_chart(fig, width="stretch", key=f"chart_{key}")
    with st.expander("Table view"):
        st.dataframe(data, width="stretch", hide_index=True)
    if caption:
        st.caption(caption)


def unit_picker(options: pd.DataFrame, key: str) -> tuple[str, pd.DataFrame]:
    """Choose ONE price unit first so that charts never mix units."""
    units = [u for u in ["Rs/quintal", "Rs/head", "Unverified"] if u in set(options["price_unit"])]
    unit = st.radio("Price unit", units, horizontal=True, key=f"unit_{key}",
                    help="Commodities are compared only within one price unit. 'Unverified' units are "
                         "suspected non-quintal (per bunch / per nut / per kg) or mixed reporting.")
    if unit != "Rs/quintal":
        st.warning(f"Showing commodities with price unit **{unit}**. These prices must not be compared "
                   "with Rs/quintal commodities." + (" Units are unverified and may be mixed across markets."
                                                     if unit == "Unverified" else ""))
    return unit, options[options["price_unit"] == unit]


def commodity_label(row) -> str:
    return f"{row.commodity_name} ({row.price_unit})"
