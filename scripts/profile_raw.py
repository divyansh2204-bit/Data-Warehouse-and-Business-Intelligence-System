"""Profile data/raw/*.csv and write results/data_profile.md.

All numbers in the report are computed from the files at run time.
Usage:  python scripts/profile_raw.py
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from agmarknet_dw.cleaning import market_match_key, normalise_text, parse_dates, parse_price
from agmarknet_dw.config import load_config, repo_path
from agmarknet_dw.extract import read_all
from agmarknet_dw.reference import load_commodity_reference


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join(str(v) for v in row) + " |")
    return "\n".join(lines)


def main() -> None:
    cfg = load_config()
    df = read_all(repo_path(cfg["paths"]["raw_dir"]), cfg["source"]["expected_columns"])
    df["date"] = parse_dates(df["Arrival_Date"], cfg["source"]["date_format"])
    for c in ["Min_Price", "Max_Price", "Modal_Price"]:
        df[c.lower()] = parse_price(df[c])
    df["mkey"] = df["Market"].map(market_match_key)
    out: list[str] = ["# Raw data profile", "",
                      f"Generated {datetime.now():%Y-%m-%d %H:%M} by `scripts/profile_raw.py` from `data/raw/`.", ""]

    per_file = df.groupby("source_file").agg(rows=("date", "size"), first_date=("date", "min"),
                                             last_date=("date", "max"), states=("State", "nunique"),
                                             districts=("District", "nunique"), raw_markets=("Market", "nunique"),
                                             commodities=("Commodity_Code", "nunique")).reset_index()
    per_file["first_date"] = per_file["first_date"].dt.date
    per_file["last_date"] = per_file["last_date"].dt.date
    out += ["## Files", "", md_table(per_file), "", f"Total rows: **{len(df):,}**", ""]

    out += ["## Columns", "", md_table(pd.DataFrame({
        "column": cfg["source"]["expected_columns"],
        "blank_values": [int((df[c].map(normalise_text) == "").sum()) for c in cfg["source"]["expected_columns"]],
        "distinct_values": [df[c].nunique() for c in cfg["source"]["expected_columns"]],
        "values_with_leading_trailing_or_double_space": [int((df[c] != df[c].map(normalise_text)).sum())
                                                          for c in cfg["source"]["expected_columns"]],
    })), ""]

    out += ["## Dates", "", f"- Unparseable dates: {int(df['date'].isna().sum())}",
            f"- Range: {df['date'].min().date()} to {df['date'].max().date()}",
            f"- Distinct dates: {df['date'].nunique()}", ""]
    monthly = df.groupby(df["date"].dt.to_period("M")).size().rename("rows").reset_index()
    monthly["date"] = monthly["date"].astype(str)
    out += ["Rows per month:", "", md_table(monthly.rename(columns={"date": "month"})), ""]

    mn, mx, md = df["min_price"], df["max_price"], df["modal_price"]
    out += ["## Prices", "",
            f"- Non-numeric price values: {int(df[['min_price','max_price','modal_price']].isna().sum().sum())}",
            f"- Rows with any zero/negative price: {int(((mn <= 0) | (mx <= 0) | (md <= 0)).sum())}",
            f"- Rows with Min > Max: {int((mn > mx).sum())}",
            f"- Rows with Modal outside [Min, Max] (Min <= Max): {int(((mn <= mx) & ((md < mn) | (md > mx))).sum())}",
            f"- Rows with non-integer prices: {int(((mn % 1 != 0) | (mx % 1 != 0) | (md % 1 != 0)).sum())}",
            "- **No price-unit column exists.** Units are inferred per commodity in "
            "`data/reference/commodity_reference.csv` (NEEDS HUMAN VERIFICATION).", ""]

    out += ["## Categorical attributes", "", "Grade distribution:", "",
            md_table(df["Grade"].value_counts().rename_axis("grade").reset_index(name="rows")), "",
            f"Variety: {df['Variety'].nunique()} distinct values; 'Other' in "
            f"{(df['Variety'] == 'Other').mean():.1%} of rows.", ""]

    codes = df.groupby("Commodity_Code")["Commodity"].unique()
    multi = codes[codes.map(len) > 1]
    out += ["## Commodity names per code", "",
            f"{df['Commodity_Code'].nunique()} codes, {df['Commodity'].nunique()} distinct names; "
            f"{len(multi)} codes have more than one spelling:", "",
            md_table(pd.DataFrame({"commodity_code": multi.index,
                                   "spellings": [" / ".join(sorted(v)) for v in multi.values]})), ""]

    out += ["## Market names", "",
            f"- Raw market names: {df['Market'].nunique()}",
            f"- After whitespace/APMC-affix normalisation: {df.groupby(['District','mkey']).ngroups}",
            f"- Raw names with leading/trailing whitespace: "
            f"{int((df['Market'] != df['Market'].str.strip()).groupby(df['Market']).any().sum())}", "",
            "Naming eras for the largest market (example):", ""]
    big = df[df["mkey"] == df["mkey"].value_counts().index[0]]
    era = big.groupby("Market")["date"].agg(["min", "max", "size"]).reset_index()
    era["Market"] = era["Market"].map(repr)
    out += [md_table(era.rename(columns={"min": "first", "max": "last", "size": "rows"})), ""]

    cols = ["Arrival_Date", "Market", "Commodity_Code", "Variety", "Grade", "Min_Price", "Max_Price", "Modal_Price"]
    raw_exact = int(df.duplicated(subset=cols).sum())
    grain_raw = ["Arrival_Date", "Market", "Commodity_Code", "Variety", "Grade"]
    d1 = df.drop_duplicates(subset=cols)
    g1 = d1.groupby(grain_raw).size()
    cols_n = ["date", "District", "mkey", "Commodity_Code", "Variety", "Grade", "min_price", "max_price", "modal_price"]
    norm_exact = int(df.duplicated(subset=cols_n).sum())
    d2 = df.drop_duplicates(subset=cols_n)
    g2 = d2.groupby(["date", "District", "mkey", "Commodity_Code", "Variety", "Grade"]).size()
    out += ["## Duplicates and grain", "",
            "Candidate grain: (date, market, commodity code, variety, grade).", "",
            "| check | raw market names | after market-name normalisation |", "|---|---|---|",
            f"| exact duplicate rows (grain + prices) | {raw_exact:,} | {norm_exact:,} |",
            f"| conflicting groups (same grain, different prices) | {int((g1 > 1).sum()):,} | {int((g2 > 1).sum()):,} |",
            f"| rows in conflicting groups | {int(g1[g1 > 1].sum()):,} | {int(g2[g2 > 1].sum()):,} |", "",
            "Exact duplicates appear only once market names are normalised: the same report is "
            "published under two name variants during the renaming windows (around Nov 2025 and Aug 2026).", ""]

    ref = load_commodity_reference(repo_path(cfg["paths"]["commodity_reference"]))
    if not ref.empty:
        out += ["## Price units (inferred)", "",
                md_table(ref.groupby("price_unit").agg(codes=("commodity_code", "size"),
                                                        rows=("n_rows", lambda s: int(s.astype(int).sum())))
                         .reset_index()), "",
                "Non-quintal / unverified commodities:", "",
                md_table(ref[ref["price_unit"] != "Rs/quintal"][["commodity_code", "canonical_name", "price_unit",
                                                                "median_modal_price", "unit_notes"]]), ""]
    path = repo_path(cfg["paths"]["results_dir"]) / "data_profile.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(out), encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
