"""Create the `agmarknet_dw` database (if missing) and apply all DDL in sql/ddl/.

Safe to re-run: DDL uses IF NOT EXISTS / CREATE OR REPLACE. Only databases named
agmarknet_dw or agmarknet_dw_* can be targeted (see config.assert_safe_db_name).

Usage:  python scripts/init_db.py [--database agmarknet_dw]
"""
from __future__ import annotations

import argparse
import logging

from agmarknet_dw.config import db_settings
from agmarknet_dw.db import create_database, get_engine, init_schema
from agmarknet_dw.logging_utils import setup_logging


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--database", default=None, help="target database (default: DW_DATABASE / agmarknet_dw)")
    args = ap.parse_args()
    setup_logging()
    name = db_settings(args.database).database
    created = create_database(name)
    logging.info("Database %s %s", name, "created" if created else "already exists")
    engine = get_engine(name)
    init_schema(engine)
    engine.dispose()
    logging.info("Schema initialised in %s", name)


if __name__ == "__main__":
    main()
