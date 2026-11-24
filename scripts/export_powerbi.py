"""Export dimension tables, the fact table and analytical views to exports/powerbi/*.csv.

The exports folder is git-ignored. Use these files as the CSV alternative described in
docs/POWER_BI_SETUP.md.
Usage:  python scripts/export_powerbi.py [--no-views]
"""
import argparse

from agmarknet_dw.config import load_config, repo_path
from agmarknet_dw.db import get_engine
from agmarknet_dw.export import export_csv
from agmarknet_dw.logging_utils import setup_logging

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-views", action="store_true", help="export only the star-schema tables")
    args = ap.parse_args()
    setup_logging()
    engine = get_engine()
    out = repo_path(load_config()["paths"]["export_dir"])
    counts = export_csv(engine, out, include_views=not args.no_views)
    print(f"{len(counts)} objects exported to {out}")
    engine.dispose()
