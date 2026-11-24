"""Generate / refresh the reviewable reference files in data/reference/ from data/raw/.

Rows marked rule=manual (market aliases) or source=manual (commodities) are preserved.
After editing these files, run `python scripts/run_pipeline.py --rebuild`.

Usage:  python scripts/build_reference.py
"""
import logging

from agmarknet_dw.config import load_config, repo_path
from agmarknet_dw.logging_utils import setup_logging
from agmarknet_dw.reference import build_all_references

if __name__ == "__main__":
    setup_logging()
    cfg = load_config()
    p = cfg["paths"]
    stats = build_all_references(repo_path(p["raw_dir"]), repo_path(p["market_aliases"]),
                                 repo_path(p["commodity_reference"]), repo_path(p["grade_reference"]), cfg)
    logging.getLogger("build_reference").info("Reference files written: %s", stats)
