# Project explanation

## The problem

India's Agmarknet portal publishes daily price reports from regulated agricultural markets (APMCs):
for each market, commodity, variety and grade, the minimum, maximum and modal (most frequent) price of
the day. The data is valuable for understanding food-price trends, regional price gaps and volatility,
but it arrives as flat CSV extracts with real-world defects:

- **Markets get renamed.** `Nasik` became `Nasik APMC` and then `APMC Nasik ` (with a trailing space)
  between Nov 2025 and Aug 2026, and most markets show the same pattern. Naively, one market becomes
  three, and its price history splits.
- **The same report is published twice** during those renaming windows, creating thousands of duplicates.
- **Commodity names vary** for the same code (`Arhar (Tur/Red Gram)(Whole)` vs `Red gram/Arhar/Tur(whole)`).
- **There is no unit column.** Most prices are Rs/quintal, but livestock is per animal, and some markets
  report leafy vegetables per bunch. Averaging these together gives meaningless numbers.
- A few rows have impossible prices (zero, or modal outside the min–max range).

## What was built

1. **A layered PostgreSQL warehouse** (`agmarknet_dw`). Raw rows are kept exactly as received. A staging
   layer holds cleaned and standardised rows. A **star schema** holds one fact row per date × market ×
   commodity × variety × grade, and analytical views sit on top.
2. **An idempotent, incremental Python ETL pipeline.** New files are detected by content hash, each run
   is a single all-or-nothing transaction, every source row's outcome is recorded, and a full rebuild
   from the raw layer is possible.
3. **Reviewable reference data.** A market-alias file auto-merges only obvious spelling variants. Possible
   renames are flagged for a person to decide, with supporting evidence. A commodity reference
   standardises names and classifies units.
4. **An analytical SQL layer**: 21 reusable views and 18 analytical queries (trends, state and market
   comparisons, dispersion, month-over-month and like-for-like changes, rolling averages, seasonality,
   coverage, gaps, volatility).
5. **A data-quality framework**: 58 automated checks (uniqueness, nulls, validity, referential integrity,
   source-to-warehouse reconciliation, row-count changes, refresh consistency, coverage), stored in the
   database and rendered as a report.
6. **A five-page Streamlit dashboard** (Overview, Commodity, Geographic, Volatility, Data quality) and a
   **Power BI specification**: relationships, DAX measures and page layout, plus a CSV export.
7. **103 automated tests**, run against throwaway PostgreSQL databases with synthetic test data.

## Results on the current data

- 148,493 source rows from 4 files (Nashik, Pune, Bengaluru and Kolar districts; Jan 2025 – Oct 2026)
  became **143,980 fact rows**. Every source row is accounted for: 17 quarantined, 4,076 duplicates,
  420 conflicts.
- 171 raw market spellings became 73 canonical markets. 20 canonical markets have a plausible rename that
  was deliberately **not** merged and awaits review.
- 148 commodities: 125 compared on a Rs/quintal basis, 7 livestock (Rs/head), and 16 with unverified or
  mixed units, which are kept but never compared with quintal prices.
- Data quality: 52 checks pass, 6 warn and 0 fail. The warnings describe the source (unverified units,
  reporting gaps, months with no reports, low coverage in the latest month, pending renames), not pipeline
  defects.
- Example findings (generated, NEEDS HUMAN VERIFICATION; see `results/ANALYTICS_RESULTS.md`):
  - Onion's seasonal index peaks in September–October and bottoms out in April–May.
  - FAQ-grade cereals and pulses command a premium over Non-FAQ on the same day in the same market
    (e.g. wheat about 15%).

## What the numbers mean, and what they do not

All price KPIs are **unweighted averages of market price reports**. They describe what markets reported,
but they are **not** transaction-weighted prices, because the data has no traded quantities. For the
same reason, the project reports no sales, revenue, volume or market share. Simple month-over-month
changes can reflect which markets reported rather than real price movement. The like-for-like measure
corrects for that.

## Design choices worth highlighting

- **Fail-safe defaults.** Uncertain merges stay unmerged, unknown units are "Unverified", and invalid rows
  are quarantined rather than corrected.
- **Lineage everywhere.** Each fact row points to its raw row, source file and run, and the per-row
  disposition table makes reconciliation exact rather than approximate.
- **Unit safety by construction.** Every price view carries `price_unit`, every dashboard price chart
  requires a single unit, and Power BI measures return BLANK when commodities are mixed.
- **Reproducibility.** Reference files are versioned in git, and the warehouse can be rebuilt from the
  raw layer at any time.

## Limitations and next steps

- The inferred units and commodity groups, and the market renames flagged for review, need a domain
  expert's confirmation.
- Only four districts are loaded. Adding the 2024 files (planned) needs only dropping them into `data/raw/`.
- Seasonality uses at most two years per calendar month (one for Nov–Dec). It will become more reliable
  as history is added.
- The `.pbix` now exists in `docs/powerbi/`. It was built on Windows from the CSV exports following `POWER_BI_SETUP.md`.
- A scheduler (cron or Airflow) and a hosted database would be next for production use.
