"""SYNTHETIC TEST DATA — for automated tests only. Not real Agmarknet observations.

Small purpose-built files whose expected outcomes are derived in the comments. Each row carries a
comment explaining its purpose. Places are fictional (state 'Testland', districts 'North'/'South').
"""
from __future__ import annotations

import csv
from pathlib import Path

HEADER = ["Arrival_Date", "Commodity", "Commodity_Code", "District", "Grade", "Market",
          "Max_Price", "Min_Price", "Modal_Price", "State", "Variety"]


def row(date, commodity, code, district, grade, market, mn, mx, modal, variety="Other", state="Testland"):
    return [date, commodity, str(code), district, grade, market, str(mx), str(mn), str(modal), state, variety]


# File A: initial load (24 rows) -------------------------------------------------------------
FILE_A = [
    # Tomato (78): known monthly values. Jan avg = (1000 + 1600 + 1400) / 3 = 1333.33; Feb avg = 1500
    row("01/01/2025", "Tomato", 78, "North", "Local", "Alpha", 900, 1100, 1000),
    row("02/01/2025", "Tomato", 78, "North", "Local", "Alpha", 1500, 1700, 1600),
    row("01/01/2025", "Tomato", 78, "South", "Local", "Beta", 1300, 1500, 1400),
    row("03/02/2025", "Tomato", 78, "North", "Local", "Alpha APMC", 1400, 1600, 1500),   # APMC-suffix variant
    row("03/02/2025", "Tomato", 78, "South", "Local", "Beta", 1400, 1600, 1500),
    row("03/02/2025", "Tomato", 78, "North", "Local", "APMC Alpha ", 1400, 1600, 1500),  # exact dup after market std.
    row("01/01/2025", "Tomato", 78, "South", "Local", "Beta", 1300, 1500, 1450),         # conflict: first (1400) kept
    # Onion (23): two spellings for one code; blank variety
    row("01/01/2025", "Onion", 23, "North", "Local", "Alpha", 1800, 2200, 2000, "Red"),
    row("02/01/2025", "Onion", 23, "North", "Local", "Alpha", 1700, 2100, 1900, "Red"),
    row("01/01/2025", "Onion Red", 23, "South", "Local", "Beta", 1900, 2100, 2000, "Red"),
    row("02/01/2025", "Onion", 23, "South", "FAQ", "Beta", 1500, 1700, 1600, ""),         # variety -> 'Unknown'
    # Cow (212): livestock, Rs/head
    row("01/01/2025", "Cow", 212, "South", "Local", "Beta", 30000, 40000, 35000, "Cow"),
    # Invalid rows -> quarantine
    row("05/01/2025", "Tomato", 78, "North", "Local", "Alpha", 0, 1000, 800),            # non-positive price
    row("05/01/2025", "Tomato", 78, "South", "Local", "Beta", 1000, 1200, 1300),         # modal > max
    row("06/01/2025", "Tomato", 78, "North", "Local", "Alpha", 1500, 1200, 1300),        # min > max
    row("31/02/2025", "Tomato", 78, "South", "Local", "Beta", 1000, 1200, 1100),         # invalid date
    row("07/01/2025", "Tomato", 78, "South", "Local", "Beta", "abc", 1200, 1100),        # non-numeric
    row("07/01/2025", "Tomato", 78, "South", "Local", "", 1000, 1200, 1100),             # missing market
    # Potato (24): market renames. Delta -> Deltaa (no date overlap: merge); Omega/Omegaa overlap: review
    row("10/01/2025", "Potato", 24, "North", "Local", "Delta", 1000, 1200, 1100),
    row("10/03/2025", "Potato", 24, "North", "Local", "Deltaa", 1000, 1200, 1100),
    row("15/01/2025", "Potato", 24, "North", "Local", "Omega", 900, 1100, 1000),
    row("15/02/2025", "Potato", 24, "North", "Local", "Omega", 900, 1100, 1000),
    row("10/02/2025", "Potato", 24, "North", "Local", "Omegaa", 900, 1100, 1000),     # overlaps Omega
    row("20/03/2025", "Potato", 24, "North", "Local", "Omegaa", 900, 1100, 1000),
]

EXPECTED_A = {"rows": 24, "quarantined": 6, "exact_duplicates": 1, "conflicts_discarded": 1, "fact_rows": 16,
              "markets": 5, "commodities": 4}

# File B: incremental load ---------------------------------------------------------------------
FILE_B = [
    row("01/01/2025", "Tomato", 78, "North", "Local", "Alpha", 900, 1100, 1000),          # identical to existing
    row("03/02/2025", "Tomato", 78, "South", "Local", "Beta", 1400, 1600, 1550),          # conflicts with existing
    row("04/03/2025", "Tomato", 78, "South", "Local", "Beta", 1500, 1700, 1600),          # new
    row("05/03/2025", "Tomato", 78, "South", "Local", "Beta APMC", 1600, 1800, 1700),     # new; name not in alias file
]
EXPECTED_B = {"loaded": 2, "duplicate_of_existing": 1, "conflict_with_existing": 1}


def write_csv(path: Path, rows: list[list[str]], header: list[str] = HEADER) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    return path
