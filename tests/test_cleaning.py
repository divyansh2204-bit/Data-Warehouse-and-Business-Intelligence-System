import numpy as np
import pandas as pd
import pytest

from agmarknet_dw import cleaning as C


@pytest.mark.parametrize("raw,expected", [
    ("  Pune  (Manjri) ", "Pune (Manjri)"), ("A B", "A B"), (None, ""), (np.nan, ""), ("x\t\ny", "x y"),
])
def test_normalise_text(raw, expected):
    assert C.normalise_text(raw) == expected


@pytest.mark.parametrize("raw,expected", [
    ("Nasik", "Nasik"), ("Nasik APMC", "Nasik"), ("APMC Nasik ", "Nasik"), ("apmc  Pune(Moshi) ", "Pune(Moshi)"),
    ("Premium Krushi Utpanna Bazar  APMC", "Premium Krushi Utpanna Bazar"), ("APMCville", "APMCville"),
])
def test_market_base_name(raw, expected):
    assert C.market_base_name(raw) == expected


def test_clean_place_name_title_cases_all_caps():
    assert C.clean_place_name(" MAHARASHTRA ") == "Maharashtra"
    assert C.clean_place_name("Bengaluru") == "Bengaluru"


def test_parse_dates():
    s = pd.Series(["01/01/2025", "31/02/2025", "2025-01-01", "", " 15/08/2026 ", "01/01/1990"])
    out = C.parse_dates(s, min_valid="2000-01-01")
    assert out[0] == pd.Timestamp("2025-01-01")
    assert out[[1, 2, 3, 5]].isna().all()
    assert out[4] == pd.Timestamp("2026-08-15")


def test_parse_price():
    out = C.parse_price(pd.Series(["1,250", " 900 ", "abc", "", "12.5"]))
    assert out[0] == 1250 and out[1] == 900 and out[4] == 12.5
    assert np.isnan(out[2]) and np.isnan(out[3])


def test_parse_commodity_code():
    out = C.parse_commodity_code(pd.Series(["23", "23.0", "x", "", "-4", "2.5"]))
    assert out.tolist()[:2] == [23, 23]
    assert out[2:].isna().all()


def _frame(**overrides):
    base = {"Arrival_Date": "01/01/2025", "Commodity": "Onion", "Commodity_Code": "23", "District": "D",
            "Grade": "Local", "Market": "M", "Max_Price": "200", "Min_Price": "100", "Modal_Price": "150",
            "State": "S", "Variety": "Other"}
    base.update(overrides)
    return pd.DataFrame([base])


@pytest.mark.parametrize("overrides,reason", [
    ({}, ""),
    ({"Min_Price": "0"}, C.R_NON_POSITIVE),
    ({"Modal_Price": "250"}, C.R_MODAL_OUT_OF_RANGE),
    ({"Min_Price": "300", "Modal_Price": "250"}, C.R_MIN_GT_MAX),
    ({"Arrival_Date": "32/01/2025"}, C.R_INVALID_DATE),
    ({"Max_Price": "n/a"}, C.R_NON_NUMERIC),
    ({"Market": "  "}, C.R_MISSING_REQUIRED),
    ({"Commodity_Code": "abc"}, C.R_INVALID_CODE),
])
def test_quarantine_reasons(overrides, reason):
    out = C.clean_frame(_frame(**overrides))
    assert out.loc[0, "quarantine_reason"].split(";")[0] == reason


def test_multiple_reasons_are_joined():
    out = C.clean_frame(_frame(Arrival_Date="bad", Min_Price="0"))
    assert set(out.loc[0, "quarantine_reason"].split(";")) == {C.R_INVALID_DATE, C.R_NON_POSITIVE}


def test_blank_variety_and_grade_become_unknown():
    out = C.clean_frame(_frame(Variety=" ", Grade=""))
    assert out.loc[0, "variety"] == "Unknown" and out.loc[0, "grade"] == "Unknown"


def test_deduplicate_exact_and_conflicts_keep_first():
    df = pd.DataFrame({
        "k": ["a", "a", "a", "b", "c", "c"],
        "min_price": [1, 1, 1, 5, 7, 7], "max_price": [3, 3, 3, 6, 9, 9], "modal_price": [2, 2, 2.5, 5, 8, 8],
        "source_file_order": [1, 1, 2, 1, 1, 1], "source_row_number": [1, 2, 1, 3, 4, 5],
    })
    kept, conflicts, n_exact = C.deduplicate(df, grain=["k"])
    assert n_exact == 2                                   # one 'a' and one 'c' exact duplicate
    assert sorted(kept["k"]) == ["a", "b", "c"]
    assert kept.set_index("k").loc["a", "modal_price"] == 2  # first occurrence kept
    assert len(conflicts) == 2 and conflicts["kept"].sum() == 1
    assert conflicts.loc[conflicts["kept"], "modal_price"].item() == 2
