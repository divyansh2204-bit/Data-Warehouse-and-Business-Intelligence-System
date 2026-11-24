"""Transformations: market alias rules, commodity standardisation, unit classification, transform()."""
import pandas as pd
import pytest

from agmarknet_dw.cleaning import parse_dates, parse_price
from agmarknet_dw.config import load_config
from agmarknet_dw.reference import (build_commodity_reference, build_market_aliases, is_rename_candidate)
from agmarknet_dw.transform import transform
from synthetic_data import FILE_A, HEADER


def _raw(rows=FILE_A):
    df = pd.DataFrame(rows, columns=HEADER)
    df["arrival_date"] = parse_dates(df["Arrival_Date"])
    df["modal_price"] = parse_price(df["Modal_Price"])
    return df


@pytest.mark.parametrize("a,b,expected", [
    ("Chandvad", "Chandwad", True),
    ("Pune", "Pune(Manjri)", False),                       # sub-yard, different market
    ("Pune(Khadiki)", "Pune(Moshi)", False),
    ("Malegaon", "Pimpalgaon", False),                     # similar ending, different town
    ("Binny Mill (F&V), Bengaluru", "Binny Mill (FF&V) Bengaluru", True),
    ("Pimpalgaon", "Pimpalgaon Baswant", True),
    ("Shree Rameshwar Krushi Market", "Shri Rameshwar Krushi Market, M.Nagar", True),
])
def test_is_rename_candidate(a, b, expected):
    assert is_rename_candidate(a, b) is expected


def test_market_aliases_rules():
    df = _raw()
    a = build_market_aliases(df[df["arrival_date"].notna()])
    by = a.set_index("raw_name")
    assert by.loc["Alpha APMC", "canonical_name"] == "Alpha" and by.loc["Alpha APMC", "rule"] == "apmc_affix"
    assert by.loc["APMC Alpha", "canonical_name"] == "Alpha"          # raw name stored whitespace-normalised
    assert by.loc["Deltaa", "rule"] == "date_rename_no_overlap"
    assert by.loc["Deltaa", "canonical_name"] == by.loc["Delta", "canonical_name"]
    # Overlapping similar names are NOT merged and are flagged.
    assert by.loc["Omegaa", "canonical_name"] == "Omegaa" and by.loc["Omega", "canonical_name"] == "Omega"
    assert by.loc["Omegaa", "review_flag"] == "needs_review"
    assert "" not in by.index


def test_manual_alias_rows_are_preserved():
    df = _raw()
    first = build_market_aliases(df[df["arrival_date"].notna()])
    manual = first.copy()
    manual.loc[manual["raw_name"] == "Omegaa", ["canonical_name", "rule"]] = ["Omega", "manual"]
    rebuilt = build_market_aliases(df[df["arrival_date"].notna()], existing=manual)
    row = rebuilt[rebuilt["raw_name"] == "Omegaa"].iloc[0]
    assert row["canonical_name"] == "Omega" and row["rule"] == "manual"


def test_commodity_reference_standardises_names_and_units():
    ref = build_commodity_reference(_raw()).set_index("commodity_code")
    assert ref.loc[23, "canonical_name"] == "Onion"                 # 3 x 'Onion' vs 1 x 'Onion Red'
    assert ref.loc[23, "name_variants"] == "Onion | Onion Red"
    assert ref.loc[212, "price_unit"] == "Rs/head" and not ref.loc[212, "is_quintal_comparable"]
    assert ref.loc[78, "price_unit"] == "Rs/quintal" and ref.loc[78, "is_quintal_comparable"]


def test_transform_outcomes_reconcile():
    raw = pd.DataFrame(FILE_A, columns=HEADER)
    raw.insert(0, "raw_id", range(1, len(raw) + 1))
    raw["source_file_id"], raw["source_file_order"] = 1, 1
    raw["source_row_number"] = range(1, len(raw) + 1)
    df = _raw()
    aliases = build_market_aliases(df[df["arrival_date"].notna()])
    com = build_commodity_reference(df)
    res = transform(raw, aliases, com, load_config())
    s = res.stats
    assert (s["rows_in"], s["quarantined"], s["exact_duplicates_dropped"], s["conflict_rows_discarded"], s["rows_kept"]) \
        == (24, 6, 1, 1, 16)
    st = res.staged.set_index("raw_id")
    assert st.loc[6, "dedup_status"] == "exact_duplicate"           # 'APMC Alpha ' copy
    assert st.loc[7, "dedup_status"] == "conflict_discarded"        # later conflicting Beta row
    assert st.loc[3, "dedup_status"] == "kept"
    assert st.loc[10, "commodity_name"] == "Onion"                  # 'Onion Red' standardised
    assert st.loc[11, "variety"] == "Unknown"
    assert set(res.conflicts["raw_id"]) == {3, 7}


def test_transform_unmapped_market_uses_fallback():
    raw = pd.DataFrame([FILE_A[0]], columns=HEADER)
    raw["Market"] = "APMC Zeta "
    raw.insert(0, "raw_id", [1])
    raw["source_file_id"], raw["source_file_order"], raw["source_row_number"] = 1, 1, 1
    res = transform(raw, pd.DataFrame(columns=["district", "raw_name", "canonical_name", "rule"]),
                    pd.DataFrame(columns=["commodity_code", "canonical_name"]), load_config())
    assert res.staged.loc[0, "market_name"] == "Zeta"
    assert res.staged.loc[0, "market_alias_rule"] == "fallback_unreviewed"
    assert res.unmapped_markets == [("North", "APMC Zeta")]
    assert res.unknown_commodity_codes == [78]
