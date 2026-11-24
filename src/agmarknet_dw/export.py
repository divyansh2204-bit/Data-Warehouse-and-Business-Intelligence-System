"""Export warehouse tables and analytical views to CSV for Power BI (exports/powerbi/, git-ignored)."""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.engine import Engine

log = logging.getLogger(__name__)

TABLES = ["dw.dim_date", "dw.dim_market", "dw.dim_commodity", "dw.dim_variety", "dw.dim_grade",
          "dw.fact_market_prices"]
VIEWS = ["v_monthly_commodity_price", "v_monthly_market_commodity_price", "v_monthly_state_commodity_price",
         "v_commodity_mom_change", "v_commodity_mom_like_for_like", "v_commodity_daily_rolling",
         "v_market_price_dispersion", "v_market_relative_price", "v_seasonal_profile",
         "v_market_reporting_coverage", "v_market_reporting_gaps", "v_series_completeness",
         "v_monthly_coverage_summary", "v_commodity_summary", "v_price_extremes", "v_price_scale_outliers",
         "v_kpi_overview", "v_dq_quarantine_summary", "v_dq_conflicts_by_month", "v_dq_latest_results"]


def export_csv(engine: Engine, out_dir: Path, include_views: bool = True) -> dict[str, int]:
    """COPY each object to <out_dir>/<schema>__<name>.csv (UTF-8, header, ISO dates)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    objects = TABLES + ([f"analytics.{v}" for v in VIEWS] if include_views else [])
    counts: dict[str, int] = {}
    raw = engine.raw_connection()
    try:
        dbapi = raw.driver_connection
        with dbapi.cursor() as cur:
            cur.execute("SET DateStyle = 'ISO, YMD'")
            for obj in objects:
                path = out_dir / f"{obj.replace('.', '__')}.csv"
                n = 0
                with open(path, "wb") as fh:
                    with cur.copy(f"COPY (SELECT * FROM {obj}) TO STDOUT WITH (FORMAT csv, HEADER true)") as cp:
                        for block in cp:
                            fh.write(block)
                with engine.connect() as conn:
                    n = conn.execute(sa.text(f"SELECT count(*) FROM {obj}")).scalar_one()
                counts[obj] = n
                log.info("Exported %s (%d rows) -> %s", obj, n, path.name)
    finally:
        raw.close()
    lines = [f"Exported {datetime.now():%Y-%m-%d %H:%M} from database agmarknet_dw", ""]
    lines += [f"{o}: {n} rows" for o, n in counts.items()]
    (out_dir / "_manifest.txt").write_text("\n".join(lines), encoding="utf-8")
    return counts
