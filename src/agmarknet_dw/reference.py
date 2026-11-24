"""Build the reviewable reference files in data/reference/.

* market_aliases.csv     raw market name -> canonical market (per district)
* commodity_reference.csv Commodity_Code -> canonical name, price unit, group
* grade_reference.csv     grade descriptions

Rules for market aliases (spec section 15):
  identity / whitespace / apmc_affix  -> clear variants, auto-merged (confidence high)
  date_rename_no_overlap              -> similar names whose date ranges do not overlap,
                                         auto-merged (confidence medium)
  needs_review                        -> similar names with overlapping date ranges;
                                         NOT merged (review_flag = needs_review)
  manual                              -> rows edited by a reviewer; preserved on rebuild
"""
from __future__ import annotations

import logging
import re
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd

from .cleaning import clean_place_name, market_base_name, normalise_text
from .reference_data import (
    COMMODITY_GROUPS, GENERIC_MARKET_TOKENS, GRADES, LIVESTOCK_CODES, UNVERIFIED_UNIT_CODES,
)

log = logging.getLogger(__name__)

ALIAS_COLUMNS = [
    "raw_name", "canonical_name", "district", "state", "rule", "confidence", "review_flag",
    "candidate_match", "first_seen", "last_seen", "n_rows", "notes",
]
COMMODITY_COLUMNS = [
    "commodity_code", "canonical_name", "name_variants", "price_unit", "unit_confidence",
    "is_quintal_comparable", "commodity_group", "n_rows", "median_modal_price", "unit_notes", "source",
]

UNIT_QUINTAL = "Rs/quintal"
UNIT_HEAD = "Rs/head"
UNIT_UNVERIFIED = "Unverified"


# --------------------------------------------------------------------------- markets
def _tokens(name: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", name.lower()) if t]


def _distinctive_token(name: str) -> str:
    for t in _tokens(name):
        if t not in GENERIC_MARKET_TOKENS and len(t) >= 4:
            return t
    return ""


def _paren(name: str) -> str:
    m = re.search(r"\(([^)]*)\)", name)
    return m.group(1).strip().lower() if m else ""


def is_rename_candidate(a: str, b: str) -> bool:
    """Heuristic: could markets `a` and `b` (already APMC/whitespace-normalised) be one market?

    Sub-yards are distinguished by a parenthetical qualifier (`Pune(Manjri)` vs `Pune`), so
    names whose parenthetical parts are absent on one side or clearly different are never
    candidates ('(F&V)' vs '(FF&V)' are similar enough to be compared).
    """
    if a.lower() == b.lower():
        return False
    pa, pb = _paren(a), _paren(b)
    if bool(pa) != bool(pb) or (pa and SequenceMatcher(None, pa, pb).ratio() < 0.7):
        return False
    la, lb = a.lower(), b.lower()
    if la[:3] == lb[:3] and SequenceMatcher(None, la, lb).ratio() >= 0.75:
        return True
    short, long_ = sorted([la, lb], key=len)
    if long_.startswith(short + " "):
        return True
    ta, tb = _distinctive_token(a), _distinctive_token(b)
    return bool(ta) and ta == tb


def overlap_evidence(work: pd.DataFrame, ka: tuple[str, str], kb: tuple[str, str]) -> str:
    """Describe reports that two market-name groups share on the same day (same commodity,
    variety and grade): how many such keys exist and how many carry identical prices."""
    key = ["arrival_date", "code", "variety", "grade"]
    a = work[(work["district"] == ka[0]) & (work["base_key"] == ka[1])][key + ["prices"]]
    b = work[(work["district"] == kb[0]) & (work["base_key"] == kb[1])][key + ["prices"]]
    m = a.drop_duplicates(key).merge(b.drop_duplicates(key), on=key, suffixes=("_a", "_b"))
    if m.empty:
        return ""
    same = int((m["prices_a"] == m["prices_b"]).sum())
    return f"{len(m)} same-day shared report keys, {same} ({same / len(m):.0%}) with identical prices"


def build_market_aliases(df: pd.DataFrame, existing: pd.DataFrame | None = None) -> pd.DataFrame:
    """df needs columns Market, District, State and a parsed `arrival_date`."""
    df = df[df["Market"].map(normalise_text) != ""]
    work = pd.DataFrame({
        "raw_name": df["Market"].map(normalise_text),
        "district": df["District"].map(clean_place_name),
        "state": df["State"].map(clean_place_name),
        "arrival_date": df["arrival_date"],
    })
    work_full = work.assign(
        base_key=work["raw_name"].map(market_base_name).str.lower(),
        code=df["Commodity_Code"].map(normalise_text), variety=df["Variety"].map(normalise_text),
        grade=df["Grade"].map(normalise_text), prices=df["Min_Price"].map(normalise_text) + "/" +
        df["Max_Price"].map(normalise_text) + "/" + df["Modal_Price"].map(normalise_text),
    )
    stats = (work.groupby(["district", "state", "raw_name"], as_index=False)
             .agg(first_seen=("arrival_date", "min"), last_seen=("arrival_date", "max"),
                  n_rows=("arrival_date", "size")))
    stats["base"] = stats["raw_name"].map(market_base_name)
    stats["base_key"] = stats["base"].str.lower()

    # Step 1: clear variants (whitespace / APMC affix) share a base key.
    groups = (stats.groupby(["district", "base_key"], as_index=False)
              .agg(first_seen=("first_seen", "min"), last_seen=("last_seen", "max"), n_rows=("n_rows", "sum")))
    best_base = (stats.sort_values(["n_rows", "base"], ascending=[False, True])
                 .drop_duplicates(["district", "base_key"])[["district", "base_key", "base"]])
    groups = groups.merge(best_base, on=["district", "base_key"])

    # Step 2: similar base names within a district -> merge if date ranges do not overlap.
    parent = {(r.district, r.base_key): (r.district, r.base_key) for r in groups.itertuples()}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    span = {(r.district, r.base_key): (r.first_seen, r.last_seen) for r in groups.itertuples()}
    members = {k: [k] for k in parent}

    def overlaps(k1, k2) -> bool:
        (f1, l1), (f2, l2) = span[k1], span[k2]
        return f1 <= l2 and f2 <= l1

    # Collect candidate pairs first so ambiguous (one-to-many) matches can be detected.
    pairs = []
    for district, g in groups.groupby("district"):
        rows = list(g.itertuples())
        for i, a in enumerate(rows):
            for b in rows[i + 1:]:
                if is_rename_candidate(a.base, b.base):
                    pairs.append(((district, a.base_key), (district, b.base_key), a.base, b.base))
    n_partners: dict[tuple[str, str], int] = {}
    for ka, kb, _, _ in pairs:
        n_partners[ka] = n_partners.get(ka, 0) + 1
        n_partners[kb] = n_partners.get(kb, 0) + 1

    review: dict[tuple[str, str], list[str]] = {}
    evidence: dict[tuple[str, str], list[str]] = {}
    merged_by_rename: set[tuple[str, str]] = set()
    for ka, kb, base_a, base_b in pairs:
        ev = overlap_evidence(work_full, ka, kb)
        if ev:
            evidence.setdefault(ka, []).append(f"vs '{base_b}': {ev}")
            evidence.setdefault(kb, []).append(f"vs '{base_a}': {ev}")
        unambiguous = n_partners[ka] == 1 and n_partners[kb] == 1
        if overlaps(ka, kb) or not unambiguous:
            review.setdefault(ka, []).append(base_b)
            review.setdefault(kb, []).append(base_a)
            continue
        ra, rb = find(ka), find(kb)
        if ra != rb:
            parent[rb] = ra
            members[ra].extend(members.pop(rb))
            merged_by_rename.update({ka, kb})

    groups["root"] = [find((r.district, r.base_key)) for r in groups.itertuples()]
    # Canonical name of a merged cluster = base with most observations.
    cluster_canon = (groups.sort_values(["n_rows", "base"], ascending=[False, True])
                     .drop_duplicates("root").set_index("root")["base"].to_dict())
    groups["canonical_name"] = groups["root"].map(cluster_canon)
    gmap = groups.set_index(["district", "base_key"])

    out = []
    for r in stats.itertuples():
        g = gmap.loc[(r.district, r.base_key)]
        key = (r.district, r.base_key)
        if g["canonical_name"].lower() != r.base_key:
            rule, conf = "date_rename_no_overlap", "medium"
            note = f"Name '{r.base}' replaced by/replaces '{g['canonical_name']}' with no date overlap"
        elif r.raw_name == g["canonical_name"]:
            rule, conf, note = "identity", "high", ""
        elif normalise_text(r.raw_name).lower() == r.base_key:
            rule, conf, note = "whitespace", "high", "Whitespace/case variant"
        else:
            rule, conf, note = "apmc_affix", "high", "'APMC' prefix/suffix removed"
        if key in merged_by_rename and rule != "date_rename_no_overlap" and not note:
            note = "Cluster includes a date-based rename"
        candidates = sorted(set(review.get(key, [])))
        ev_text = "; ".join(evidence.get(key, []))
        out.append({
            "raw_name": r.raw_name, "canonical_name": g["canonical_name"], "district": r.district,
            "state": r.state, "rule": rule, "confidence": conf,
            "review_flag": "needs_review" if candidates else "",
            "candidate_match": " | ".join(candidates),
            "first_seen": r.first_seen.date().isoformat(), "last_seen": r.last_seen.date().isoformat(),
            "n_rows": int(r.n_rows),
            "notes": (note + ("; " if note and candidates else "") +
                      ("Similar name(s) with overlapping dates or ambiguous match - left unmerged pending review"
                       if candidates else "") + (f" [evidence: {ev_text}]" if ev_text else "")),
        })
    aliases = pd.DataFrame(out, columns=ALIAS_COLUMNS)

    if existing is not None and not existing.empty:
        manual = existing[existing["rule"].eq("manual")]
        if not manual.empty:
            keys = set(zip(manual["district"], manual["raw_name"]))
            aliases = aliases[[(d, n) not in keys for d, n in zip(aliases["district"], aliases["raw_name"])]]
            aliases = pd.concat([aliases, manual[ALIAS_COLUMNS]], ignore_index=True)
    return aliases.sort_values(["district", "canonical_name", "raw_name"]).reset_index(drop=True)


# --------------------------------------------------------------------------- commodities
def build_commodity_reference(df: pd.DataFrame, existing: pd.DataFrame | None = None) -> pd.DataFrame:
    """df needs Commodity, Commodity_Code (raw strings) and numeric `modal_price`."""
    work = pd.DataFrame({
        "commodity_code": pd.to_numeric(df["Commodity_Code"], errors="coerce"),
        "name": df["Commodity"].map(normalise_text),
        "modal_price": df["modal_price"],
    }).dropna(subset=["commodity_code"])
    work["commodity_code"] = work["commodity_code"].astype(int)
    rows = []
    for code, g in work.groupby("commodity_code"):
        counts = g["name"].value_counts()
        top = counts[counts == counts.max()].index
        canonical = sorted(top)[0]
        if code in LIVESTOCK_CODES:
            unit, conf, comparable, note = UNIT_HEAD, "high", False, "Livestock: price per animal"
        elif code in UNVERIFIED_UNIT_CODES:
            unit, conf, comparable, note = UNIT_UNVERIFIED, "low", False, UNVERIFIED_UNIT_CODES[code]
        else:
            unit, conf, comparable, note = UNIT_QUINTAL, "assumed", True, "Agmarknet default unit (Rs/quintal)"
        rows.append({
            "commodity_code": int(code), "canonical_name": canonical,
            "name_variants": " | ".join(sorted(counts.index)),
            "price_unit": unit, "unit_confidence": conf, "is_quintal_comparable": comparable,
            "commodity_group": COMMODITY_GROUPS.get(int(code), "Unclassified"),
            "n_rows": int(len(g)), "median_modal_price": float(g["modal_price"].median()),
            "unit_notes": note, "source": "generated",
        })
    ref = pd.DataFrame(rows, columns=COMMODITY_COLUMNS)
    if existing is not None and not existing.empty:
        manual = existing[existing["source"].eq("manual")]
        if not manual.empty:
            ref = pd.concat([ref[~ref["commodity_code"].isin(manual["commodity_code"])],
                             manual[COMMODITY_COLUMNS]], ignore_index=True)
    return ref.sort_values("commodity_code").reset_index(drop=True)


def build_grade_reference(grades: list[str]) -> pd.DataFrame:
    rows = []
    for g in sorted(set(grades) | {"Unknown"}):
        desc, gtype = GRADES.get(g, (f"Grade '{g}' (no description)", "Other"))
        rows.append({"grade_name": g, "grade_description": desc, "grade_type": gtype})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- IO helpers
def read_reference(path: Path) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def load_market_aliases(path: Path) -> pd.DataFrame:
    df = read_reference(path)
    if df.empty:
        return pd.DataFrame(columns=ALIAS_COLUMNS)
    return df


def load_commodity_reference(path: Path) -> pd.DataFrame:
    df = read_reference(path)
    if df.empty:
        return pd.DataFrame(columns=COMMODITY_COLUMNS)
    df["commodity_code"] = df["commodity_code"].astype(int)
    df["is_quintal_comparable"] = df["is_quintal_comparable"].str.lower().isin(["true", "1", "yes"])
    return df


def build_all_references(raw_dir: Path, alias_path: Path, commodity_path: Path, grade_path: Path,
                         cfg: dict) -> dict[str, int]:
    """Read every raw file and (re)write the three reference CSVs, preserving manual rows."""
    from .cleaning import parse_dates, parse_price
    from .extract import read_all

    df = read_all(Path(raw_dir), cfg["source"]["expected_columns"], cfg["source"]["file_glob"])
    df["arrival_date"] = parse_dates(df["Arrival_Date"], cfg["source"]["date_format"])
    df["modal_price"] = parse_price(df["Modal_Price"])
    df = df[df["arrival_date"].notna()]

    aliases = build_market_aliases(df, read_reference(alias_path))
    Path(alias_path).parent.mkdir(parents=True, exist_ok=True)
    aliases.to_csv(alias_path, index=False)
    com = build_commodity_reference(df, read_reference(commodity_path))
    com.to_csv(commodity_path, index=False)
    grades = build_grade_reference(df["Grade"].map(normalise_text).replace("", "Unknown").unique().tolist())
    grades.to_csv(grade_path, index=False)
    return {
        "alias_rows": len(aliases),
        "canonical_markets": aliases.groupby(["district", "canonical_name"]).ngroups,
        "needs_review_rows": int((aliases["review_flag"] == "needs_review").sum()),
        "commodity_codes": len(com),
        "grades": len(grades),
    }
