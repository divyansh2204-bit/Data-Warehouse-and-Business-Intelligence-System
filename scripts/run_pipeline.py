"""Run the ETL pipeline: load any new files from data/raw/ into the warehouse.

Re-running is safe: files whose content (SHA-256) was already loaded are skipped, and the
fact table's unique grain constraint prevents duplicate fact rows.

Usage:
  python scripts/run_pipeline.py            # incremental load
  python scripts/run_pipeline.py --rebuild  # re-derive staging/dims/fact from the raw layer
                                            # (use after editing data/reference/*.csv)
"""
from __future__ import annotations

import argparse
import json
import logging

from agmarknet_dw.db import get_engine, init_schema
from agmarknet_dw.logging_utils import setup_logging
from agmarknet_dw.pipeline import run_pipeline


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rebuild", action="store_true", help="rebuild warehouse tables from the raw layer")
    ap.add_argument("--raw-dir", default=None, help="override raw data directory")
    ap.add_argument("--database", default=None)
    args = ap.parse_args()
    setup_logging()
    engine = get_engine(args.database)
    init_schema(engine)  # idempotent; keeps DDL and views current
    summary = run_pipeline(engine, raw_dir=args.raw_dir, rebuild=args.rebuild)
    logging.info("Summary:\n%s", json.dumps({
        "run_id": summary.run_id, "status": summary.status, "seconds": summary.seconds,
        "stats": summary.stats, "integrity": summary.integrity, "row_counts": summary.row_counts}, indent=2))
    engine.dispose()


if __name__ == "__main__":
    main()
