"""Pure cleaning functions for Agmarknet price records.

Every function here is deterministic and free of I/O so it can be unit tested in isolation.
"""
from __future__ import annotations

import re
import unicodedata

import numpy as np
import pandas as pd

_WS = re.compile(r"\s+")
_APMC_PREFIX = re.compile(r"^APMC\s+", re.IGNORECASE)
_APMC_SUFFIX = re.compile(r"\s+APMC$", re.IGNORECASE)

# Quarantine reason codes (kept stable: they are stored in audit.quarantine_rows).
R_MISSING_REQUIRED = "missing_required_field"
R_INVALID_DATE = "invalid_date"
R_INVALID_CODE = "invalid_commodity_code"
R_NON_NUMERIC = "non_numeric_price"
R_NON_POSITIVE = "non_positive_price"
R_MIN_GT_MAX = "min_greater_than_max"
R_MODAL_OUT_OF_RANGE = "modal_outside_min_max"

PRICE_COLS = ("Min_Price", "Max_Price", "Modal_Price")
REQUIRED_COLS = ("Arrival_Date", "Commodity_Code", "Market", "District", "State")


def normalise_text(value: object) -> str:
    """NFKC-normalise, convert non-breaking spaces, collapse internal whitespace and strip."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    s = unicodedata.normalize("NFKC", str(value)).replace(" ", " ")
    return _WS.sub(" ", s).strip()


def clean_place_name(value: object) -> str:
    """State / district names: whitespace-normalised; ALL-CAPS input is converted to Title Case."""
    s = normalise_text(value)
    if s and s.isupper():
        s = s.title()
    return s


def market_base_name(raw_market: object) -> str:
    """Strip whitespace noise and an 'APMC' prefix or suffix: 'APMC Nasik ' -> 'Nasik'."""
    s = normalise_text(raw_market)
    s = _APMC_PREFIX.sub("", s)
    s = _APMC_SUFFIX.sub("", s)
    return s.strip()


def market_match_key(raw_market: object) -> str:
    """Case-insensitive key used to group clear spelling variants of a market name."""
    return market_base_name(raw_market).lower()


def parse_dates(series: pd.Series, fmt: str = "%d/%m/%Y", min_valid: str = "2000-01-01") -> pd.Series:
    """Parse DD/MM/YYYY strings; unparseable, implausibly early or future dates become NaT."""
    parsed = pd.to_datetime(series.map(normalise_text), format=fmt, errors="coerce")
    too_early = parsed < pd.Timestamp(min_valid)
    in_future = parsed > pd.Timestamp.today().normalize() + pd.Timedelta(days=1)
    return parsed.mask(too_early | in_future)


def parse_price(series: pd.Series) -> pd.Series:
    """Convert price strings ('1,250', ' 900 ') to float; anything non-numeric becomes NaN."""
    cleaned = series.map(normalise_text).str.replace(",", "", regex=False)
    cleaned = cleaned.replace("", np.nan)
    return pd.to_numeric(cleaned, errors="coerce")


def parse_commodity_code(series: pd.Series) -> pd.Series:
    """Commodity codes are positive integers; '23.0' is accepted, anything else becomes <NA>."""
    num = pd.to_numeric(series.map(normalise_text).replace("", np.nan), errors="coerce")
    valid = num.notna() & (num > 0) & (num % 1 == 0)
    return num.where(valid).astype("Int64")


def quarantine_reasons(df: pd.DataFrame) -> pd.Series:
    """Return a semicolon-separated reason string per row ('' means the row is valid).

    Expects the typed columns produced by `clean_frame`: arrival_date, commodity_code,
    min_price, max_price, modal_price, plus the original string columns.
    """
    reasons: list[pd.Series] = []

    def flag(mask: pd.Series, code: str) -> None:
        reasons.append(pd.Series(np.where(mask, code, ""), index=df.index))

    missing_required = pd.Series(False, index=df.index)
    for col in ("market_raw", "district", "state", "commodity_raw"):
        missing_required |= df[col].eq("")
    flag(missing_required, R_MISSING_REQUIRED)
    flag(df["arrival_date"].isna(), R_INVALID_DATE)
    flag(df["commodity_code"].isna(), R_INVALID_CODE)

    prices = df[["min_price", "max_price", "modal_price"]]
    any_nan = prices.isna().any(axis=1)
    flag(any_nan, R_NON_NUMERIC)
    flag(~any_nan & (prices <= 0).any(axis=1), R_NON_POSITIVE)
    flag(~any_nan & (df["min_price"] > df["max_price"]), R_MIN_GT_MAX)
    out_of_range = (df["modal_price"] < df["min_price"]) | (df["modal_price"] > df["max_price"])
    flag(~any_nan & (df["min_price"] <= df["max_price"]) & out_of_range, R_MODAL_OUT_OF_RANGE)

    combined = reasons[0]
    for r in reasons[1:]:
        sep = pd.Series(np.where((combined != "") & (r != ""), ";", ""), index=df.index)
        combined = combined + sep + r
    return combined.astype(str)


def clean_frame(raw: pd.DataFrame, date_format: str = "%d/%m/%Y", unknown_label: str = "Unknown",
                min_valid_date: str = "2000-01-01") -> pd.DataFrame:
    """Convert a raw (all-text) source frame into typed, whitespace-normalised columns.

    Market and commodity *standardisation* happens later (see standardise.py); here we only
    clean values so that the same source always produces the same cleaned output.
    """
    out = pd.DataFrame(index=raw.index)
    out["arrival_date"] = parse_dates(raw["Arrival_Date"], date_format, min_valid_date)
    out["state"] = raw["State"].map(clean_place_name)
    out["district"] = raw["District"].map(clean_place_name)
    out["market_raw"] = raw["Market"].map(normalise_text)
    out["commodity_raw"] = raw["Commodity"].map(normalise_text)
    out["commodity_code"] = parse_commodity_code(raw["Commodity_Code"])
    variety = raw["Variety"].map(normalise_text)
    grade = raw["Grade"].map(normalise_text)
    out["variety"] = variety.where(variety != "", unknown_label)
    out["grade"] = grade.where(grade != "", unknown_label)
    out["min_price"] = parse_price(raw["Min_Price"])
    out["max_price"] = parse_price(raw["Max_Price"])
    out["modal_price"] = parse_price(raw["Modal_Price"])
    out["quarantine_reason"] = quarantine_reasons(out)
    return out


GRAIN = ["arrival_date", "market_id_key", "commodity_code", "variety", "grade"]
PRICE_FIELDS = ["min_price", "max_price", "modal_price"]


def deduplicate(df: pd.DataFrame, grain: list[str] | None = None, order_cols: list[str] | None = None
                ) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Resolve duplicates at the fact grain.

    * Exact duplicates (same grain and same three prices) are dropped, keeping the first.
    * Conflicting duplicates (same grain, different prices): the first occurrence (by
      `order_cols`) is kept; every row of each conflicting group is returned for logging.

    Returns (kept_rows, conflict_rows, n_exact_duplicates_dropped). `conflict_rows` has a
    boolean `kept` column and a `conflict_group` integer.
    """
    grain = grain or GRAIN
    order_cols = order_cols or ["source_file_order", "source_row_number"]
    ordered = df.sort_values(order_cols, kind="mergesort")
    exact_mask = ordered.duplicated(subset=grain + PRICE_FIELDS, keep="first")
    n_exact = int(exact_mask.sum())
    distinct = ordered[~exact_mask]
    in_conflict = distinct.duplicated(subset=grain, keep=False)
    conflicts = distinct[in_conflict].copy()
    conflicts["kept"] = ~conflicts.duplicated(subset=grain, keep="first")
    conflicts["conflict_group"] = conflicts.groupby(grain, sort=False, dropna=False).ngroup()
    kept = distinct[~distinct.duplicated(subset=grain, keep="first")]
    return kept, conflicts, n_exact
