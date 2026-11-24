"""Run every query in sql/analytics/ and write results/analytics/*.csv + results/ANALYTICS_RESULTS.md.

Usage:  python scripts/run_analytics.py
"""
from agmarknet_dw.analytics import run_all
from agmarknet_dw.config import load_config, repo_path
from agmarknet_dw.db import get_engine
from agmarknet_dw.logging_utils import setup_logging

if __name__ == "__main__":
    setup_logging()
    engine = get_engine()
    counts = run_all(engine, repo_path(load_config()["paths"]["results_dir"]))
    print(f"{len(counts)} queries executed")
    engine.dispose()
