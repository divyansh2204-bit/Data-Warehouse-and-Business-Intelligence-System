"""Generate / refresh the reviewable reference files in data/reference/ from data/raw/.

Rows marked rule=manual (market aliases) or source=manual (commodities) are preserved.

Usage:  python scripts/build_reference.py
"""
from __future__ import annotations

import logging

from agmarknet_dw.cleaning import parse_dates, parse_price
from agmarknet_dw.config import load_config, repo_path
from agmarknet_dw.extract import read_all
from agmarknet_dw.logging_utils import setup_logging
from agmarknet_dw.reference import (
    build_commodity_reference, build_grade_reference, build_market_aliases, read_reference,
)
from agmarknet_dw.cleaning import normalise_text

log = logging.getLogger("build_reference")


def main() -> None:
    setup_logging()
    cfg = load_config()
    p = cfg["paths"]
    df = read_all(repo_path(p["raw_dir"]), cfg["source"]["expected_columns"], cfg["source"]["file_glob"])
    df["arrival_date"] = parse_dates(df["Arrival_Date"], cfg["source"]["date_format"])
    df["modal_price"] = parse_price(df["Modal_Price"])
    df = df[df["arrival_date"].notna()]

    alias_path = repo_path(p["market_aliases"])
    aliases = build_market_aliases(df, read_reference(alias_path))
    alias_path.parent.mkdir(parents=True, exist_ok=True)
    aliases.to_csv(alias_path, index=False)
    log.info("market_aliases.csv: %d raw names -> %d canonical markets; %d rows flagged needs_review",
             len(aliases), aliases.groupby(["district", "canonical_name"]).ngroups,
             (aliases["review_flag"] == "needs_review").sum())

    com_path = repo_path(p["commodity_reference"])
    com = build_commodity_reference(df, read_reference(com_path))
    com.to_csv(com_path, index=False)
    log.info("commodity_reference.csv: %d codes; units: %s", len(com), com["price_unit"].value_counts().to_dict())

    grade_path = repo_path(p["grade_reference"])
    build_grade_reference(df["Grade"].map(normalise_text).unique().tolist()).to_csv(grade_path, index=False)
    log.info("grade_reference.csv written")


if __name__ == "__main__":
    main()
