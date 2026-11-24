"""Run the analytical SQL library (sql/analytics/q*.sql) and save results."""
from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import sqlalchemy as sa
from sqlalchemy.engine import Engine

from .config import REPO_ROOT

log = logging.getLogger(__name__)
QUERY_DIR = REPO_ROOT / "sql" / "analytics"


def query_files() -> list[Path]:
    return sorted(QUERY_DIR.glob("q*.sql"))


def query_title(path: Path) -> str:
    first = Path(path).read_text(encoding="utf-8").splitlines()[0]
    return first.lstrip("- ").strip()


def run_query(engine: Engine, path: Path) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(sa.text(Path(path).read_text(encoding="utf-8")), conn)


def _md(df: pd.DataFrame, max_rows: int) -> str:
    view = df.head(max_rows).astype(object).where(df.head(max_rows).notna(), "")
    lines = ["| " + " | ".join(map(str, view.columns)) + " |", "|" + "---|" * len(view.columns)]
    lines += ["| " + " | ".join(str(v) for v in row) + " |" for row in view.itertuples(index=False)]
    return "\n".join(lines)


def run_all(engine: Engine, out_dir: Path, max_rows_md: int = 12) -> dict[str, int]:
    out_dir = Path(out_dir)
    (out_dir / "analytics").mkdir(parents=True, exist_ok=True)
    doc = ["# Analytical query results", "",
           "> **NEEDS HUMAN VERIFICATION.** These results were generated automatically by "
           "`scripts/run_analytics.py` and have not been checked by a person. All prices are "
           "unweighted averages of market price reports (not transaction-weighted).", "",
           f"Generated {datetime.now():%Y-%m-%d %H:%M}. Full results: `results/analytics/*.csv`.", ""]
    counts = {}
    for f in query_files():
        t0 = time.perf_counter()
        df = run_query(engine, f)
        ms = (time.perf_counter() - t0) * 1000
        df.to_csv(out_dir / "analytics" / f"{f.stem}.csv", index=False)
        counts[f.stem] = len(df)
        log.info("%s: %d rows (%.0f ms)", f.stem, len(df), ms)
        doc += [f"## {query_title(f)}", "",
                f"File: `sql/analytics/{f.name}` · rows: {len(df)} · runtime: {ms:.0f} ms · "
                "status: NEEDS HUMAN VERIFICATION", "", _md(df, max_rows_md), ""]
    (out_dir / "ANALYTICS_RESULTS.md").write_text("\n".join(doc), encoding="utf-8")
    return counts
