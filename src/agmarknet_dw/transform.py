"""Transformation of raw rows into staged rows (pure pandas, no database access).

Steps: clean values -> standardise market & commodity identifiers -> validate (quarantine)
-> resolve duplicates at the fact grain.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd

from .cleaning import clean_frame, deduplicate, market_base_name

log = logging.getLogger(__name__)

# raw.market_price_raw column -> source CSV column name
RAW_TO_SOURCE = {
    "arrival_date": "Arrival_Date", "commodity": "Commodity", "commodity_code": "Commodity_Code",
    "district": "District", "grade": "Grade", "market": "Market", "max_price": "Max_Price",
    "min_price": "Min_Price", "modal_price": "Modal_Price", "state": "State", "variety": "Variety",
}

FACT_GRAIN = ["arrival_date", "state", "district", "market_name", "commodity_code", "variety", "grade"]

STAGING_COLUMNS = [
    "raw_id", "source_file_id", "source_file_order", "source_row_number", "arrival_date", "state",
    "district", "market_raw", "market_name", "market_alias_rule", "commodity_code", "commodity_raw",
    "commodity_name", "variety", "grade", "min_price", "max_price", "modal_price",
    "quarantine_reason", "dedup_status",
]


@dataclass
class TransformResult:
    staged: pd.DataFrame                    # every input row with its outcome (dedup_status)
    conflicts: pd.DataFrame                 # all rows of within-batch conflicting groups
    stats: dict[str, int] = field(default_factory=dict)
    unmapped_markets: list[tuple[str, str]] = field(default_factory=list)
    unknown_commodity_codes: list[int] = field(default_factory=list)


def standardise_markets(df: pd.DataFrame, aliases: pd.DataFrame) -> tuple[pd.DataFrame, list[tuple[str, str]]]:
    """Map (district, raw market name) to the canonical market name from market_aliases.csv.

    Names missing from the alias file fall back to the deterministic APMC/whitespace rule and
    are reported so the alias file can be regenerated and reviewed.
    """
    lookup = {}
    if not aliases.empty:
        lookup = {(d, r): (c, rule) for d, r, c, rule in
                  aliases[["district", "raw_name", "canonical_name", "rule"]].itertuples(index=False)}
    keys = list(zip(df["district"], df["market_raw"]))
    mapped = [lookup.get(k) for k in keys]
    out = df.copy()
    out["market_name"] = [m[0] if m else market_base_name(k[1]) for m, k in zip(mapped, keys)]
    out["market_alias_rule"] = [m[1] if m else "fallback_unreviewed" for m in mapped]
    unmapped = sorted({k for m, k in zip(mapped, keys) if m is None and k[1]})
    return out, unmapped


def standardise_commodities(df: pd.DataFrame, commodity_ref: pd.DataFrame) -> tuple[pd.DataFrame, list[int]]:
    """Canonical commodity name per Commodity_Code (reference file first, else the most
    frequent spelling in the batch, ties broken alphabetically)."""
    names = {}
    if not commodity_ref.empty:
        names = dict(zip(commodity_ref["commodity_code"].astype(int), commodity_ref["canonical_name"]))
    out = df.copy()
    valid = out["commodity_code"].notna()
    unknown = sorted(set(out.loc[valid, "commodity_code"].astype(int)) - set(names))
    if unknown:
        sub = out[valid & out["commodity_code"].isin(unknown)]
        counts = sub.groupby(["commodity_code", "commodity_raw"]).size().reset_index(name="n")
        counts = counts.sort_values(["commodity_code", "n", "commodity_raw"], ascending=[True, False, True])
        for code, name in counts.drop_duplicates("commodity_code")[["commodity_code", "commodity_raw"]].itertuples(index=False):
            names[int(code)] = name
    out["commodity_name"] = out["commodity_code"].map(lambda c: names.get(int(c)) if pd.notna(c) else None)
    return out, unknown


def transform(raw: pd.DataFrame, aliases: pd.DataFrame, commodity_ref: pd.DataFrame, cfg: dict) -> TransformResult:
    """raw needs: raw_id, source_file_id, source_file_order, source_row_number + source columns
    (either CSV names like 'Arrival_Date' or raw-table names like 'arrival_date')."""
    src = raw.rename(columns=RAW_TO_SOURCE)
    cleaned = clean_frame(src, date_format=cfg["source"]["date_format"],
                          unknown_label=cfg["cleaning"]["unknown_label"],
                          min_valid_date=cfg["cleaning"]["min_valid_date"])
    for c in ["raw_id", "source_file_id", "source_file_order", "source_row_number"]:
        cleaned[c] = raw[c].values
    cleaned, unmapped = standardise_markets(cleaned, aliases)
    cleaned, unknown_codes = standardise_commodities(cleaned, commodity_ref)
    if unmapped:
        log.warning("%d market name(s) not in market_aliases.csv; used fallback rule: %s",
                    len(unmapped), unmapped[:10])
    if unknown_codes:
        log.warning("Commodity codes not in commodity_reference.csv (unit set to Unverified): %s", unknown_codes)

    cleaned["quarantine_reason"] = cleaned["quarantine_reason"].replace("", None)
    is_bad = cleaned["quarantine_reason"].notna()
    valid = cleaned[~is_bad]
    kept, conflicts, n_exact = deduplicate(valid, grain=FACT_GRAIN)

    status = pd.Series("exact_duplicate", index=cleaned.index, dtype=object)
    status[is_bad] = "quarantined"
    status[kept.index] = "kept"
    if not conflicts.empty:
        status[conflicts.index[~conflicts["kept"]]] = "conflict_discarded"
    cleaned["dedup_status"] = status

    stats = {
        "rows_in": len(cleaned),
        "quarantined": int(is_bad.sum()),
        "exact_duplicates_dropped": n_exact,
        "conflict_groups": int(conflicts["conflict_group"].nunique()) if not conflicts.empty else 0,
        "conflict_rows_discarded": int((~conflicts["kept"]).sum()) if not conflicts.empty else 0,
        "rows_kept": len(kept),
        "market_names_unmapped": len(unmapped),
        "commodity_codes_unknown": len(unknown_codes),
    }
    for reason in sorted({r for rs in cleaned.loc[is_bad, "quarantine_reason"] for r in rs.split(";")}):
        stats[f"quarantine_reason:{reason}"] = int(cleaned["quarantine_reason"].fillna("").str.contains(reason).sum())
    assert stats["rows_in"] == (stats["quarantined"] + stats["exact_duplicates_dropped"]
                                + stats["conflict_rows_discarded"] + stats["rows_kept"]), "staging reconciliation failed"
    return TransformResult(cleaned[STAGING_COLUMNS], conflicts, stats, unmapped, unknown_codes)
