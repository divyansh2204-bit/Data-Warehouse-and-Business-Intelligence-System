"""Run all data-quality checks, store them in audit.dq_*, and write results/DATA_QUALITY_REPORT.md.

Exit code 1 if any check with severity 'error' fails.
Usage:  python scripts/run_quality.py
"""
import sys

from agmarknet_dw.config import load_config, repo_path
from agmarknet_dw.db import get_engine
from agmarknet_dw.logging_utils import setup_logging
from agmarknet_dw.quality import render_report, run_checks, store_results

if __name__ == "__main__":
    setup_logging()
    engine = get_engine()
    results = run_checks(engine)
    dq_run = store_results(engine, results)
    out = repo_path(load_config()["paths"]["results_dir"]) / "DATA_QUALITY_REPORT.md"
    render_report(results, engine, out)
    n = {s: sum(r.status == s for r in results) for s in ("pass", "warn", "fail")}
    print(f"dq_run {dq_run}: {n['pass']} pass, {n['warn']} warn, {n['fail']} fail -> {out}")
    for r in results:
        if r.status != "pass":
            print(f"  {r.status.upper():4} {r.check_id}: {r.observed_value} (expected {r.expected})")
    engine.dispose()
    sys.exit(1 if n["fail"] else 0)
