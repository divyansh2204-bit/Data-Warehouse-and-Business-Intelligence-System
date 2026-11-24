# Interview preparation

Questions an interviewer might ask about this project, with answers grounded in what was built.

## Data modelling

**1. What is the grain of your fact table, and how did you choose it?**
One row per price report for (arrival date, market, commodity, variety, grade). That is the most atomic
level at which the source is unique once market names are standardised. I verified this while profiling:
the only collisions were 4,076 exact duplicates and 420 conflicting groups, all of which the pipeline
resolves. The grain is enforced by a unique constraint.

**2. Why a star schema instead of keeping the normalised source or a 3NF model?**
3NF optimises for writes and avoids update anomalies. Analysis needs simple, fast, filterable joins. The
star puts measures in one fact table and denormalised, descriptive attributes in dimensions one join
away. For example, `dim_market` carries state and district instead of a state → district → market chain.

**3. Why are state and district attributes of `dim_market` rather than separate dimensions?**
They form a strict hierarchy above market, and every report belongs to exactly one market. Separate
dimensions would add joins and allow inconsistent combinations. Keeping them on the market row gives a
natural drill path: State → District → Market.

**4. Why surrogate keys?**
They decouple the warehouse from source identifiers that change, which is the whole market-renaming
problem. Several raw spellings map to one `market_id`, so history stays continuous. Integer keys also
make joins and indexes smaller. `dim_date` uses a "smart" YYYYMMDD key because dates never change and
the key is readable.

**5. How do you handle slowly changing dimensions?**
Type 1 for descriptive attributes: a corrected commodity unit overwrites the old value. Market renames
are handled by mapping all historical spellings to one canonical member, not by SCD type 2. Analysts want
one continuous series per physical market, not a new member each time the portal changes a label.

**6. Why is variety its own dimension?**
Variety labels such as "Other", "Local" and "Red" are shared across commodities, and about 70% of rows are
"Other". A separate dimension keeps the vocabulary in one place, and `is_generic` lets analysts exclude
uninformative values.

## ETL and data engineering

**7. How is the pipeline idempotent?**
At two levels. Files are registered by SHA-256 of their content, so re-running skips anything already
loaded, even if it was renamed. The fact table has a unique grain constraint and inserts use
`ON CONFLICT DO NOTHING`, so the same rows arriving in a new file can never create duplicate facts. The
tests check that a second run reports `no_new_data` and leaves every count unchanged.

**8. How do incremental loads work?**
Only new files are processed. Incoming rows whose grain already exists in the warehouse are classified as
`duplicate_of_existing` (same prices, counted) or `conflict_with_existing` (different prices: the existing
row is kept and both are logged). New dimension members are inserted, and `dim_date` is extended to whole
years as needed.

**9. What happens if a run fails halfway?**
Each run is one database transaction, so nothing is half-loaded. The run record is written on a separate
connection and marked `failed` with the error text. A test feeds a file with a missing column and checks
that every warehouse count is unchanged and the run is logged as failed.

**10. Why keep a raw layer of text columns?**
It is an immutable, auditable copy of exactly what was received. It lets you re-derive the warehouse after
a rule change (`--rebuild`) without re-reading files, and quarantined rows can be traced back to their
original values.

**11. How did you deal with the market renames?**
With a reviewable mapping file. Whitespace and "APMC" prefix/suffix variants are merged automatically
(high confidence). Similar names with non-overlapping date ranges and a one-to-one match would be merged
with medium confidence. Similar names that overlap in time, or are ambiguous, are flagged `needs_review`
and **left unmerged**, with evidence of how often they reported identical prices on the same day. A
person can then approve a merge by marking the row `manual` and rebuilding.

**12. How do you resolve duplicates?**
Exact duplicates (same grain and same prices) are dropped. For conflicts (same grain, different prices),
the first occurrence by file load order and row number is kept, and every row of the group is logged. In
the raw data there were only 58 exact duplicates. The 4,076 appeared after standardising market names,
because the portal republished reports under both old and new names.

**13. Why pandas for cleaning but SQL for loading?**
The cleaning rules (Unicode normalisation, fuzzy alias logic, multi-reason validation) are clearest and
easiest to unit test in Python. Dimension upserts, key lookups, conflict detection and inserts are set
operations that belong in the database. Bulk movement uses `COPY`.

## Analytics and KPIs

**14. Why do you insist on "unweighted average of market reports"?**
Because that is what the data supports. Each row is one market's report of a day's min, max and modal
price, with no quantities. A transaction-weighted price would need volumes. Calling the average anything
else would overstate what it measures. It is also why the project reports no sales, revenue or market share.

**15. How do you stop prices in different units from being mixed?**
Each commodity is classified as Rs/quintal, Rs/head (livestock) or Unverified. Unverified is assigned from
evidence such as leafy greens at Rs 5 or Raddish at Rs 4–40 in Pune markets against Rs 300–4,200
elsewhere. Every view groups by commodity and exposes `price_unit`. Cross-commodity rankings use only
quintal-comparable commodities and unit-free ratios. The dashboard requires one unit per chart, and the
Power BI measures return BLANK when several commodities are in context.

**16. What is the difference between your simple and like-for-like month-over-month change?**
Simple MoM compares all-market averages, so a cheap market starting to report lowers the average even if
no price changed. Like-for-like compares only markets that reported in both months. Query q08 shows the
difference as a "composition effect" in percentage points.

**17. Which window functions did you use and why?**
`LAG` for month-over-month and reporting gaps. `AVG … OVER (RANGE BETWEEN INTERVAL '6 days' PRECEDING …)`
for calendar-based rolling averages, so missing days don't distort the window, and `ROWS 2 PRECEDING` for
a 3-month moving average. `ROW_NUMBER` for highest and lowest reports, `RANK`/`DENSE_RANK` for market
rankings, and windowed `AVG` for market premium versus the cross-market mean.

**18. How do you measure reporting completeness?**
Per market and month: reporting days divided by *district trading days*, meaning days on which any market
in the same district reported. Dividing by calendar days would penalise markets for weekly holidays. Only
months inside the market's active span count, and months with zero reports there are flagged as
incomplete periods.

**19. How do you measure volatility?**
Two ways. Cross-sectional: the coefficient of variation of market monthly averages (each market weighted
once). Temporal: the standard deviation of day-to-day log changes of the modal price within each market's
own series, restricted to reports at most 7 days apart and pooled per commodity.

## Data quality and testing

**20. What does your data-quality framework check?**
58 checks in eight groups: uniqueness (grain, primary and natural keys), completeness (nulls), validity
(date ranges, price rules, unit status, scale outliers), referential integrity (orphans for every foreign
key), reconciliation (per-file raw = loaded + quarantined + duplicates + conflicts; every raw row has
exactly one disposition), row-count changes (fact delta equals rows inserted; month-over-month swings),
refresh consistency (latest run succeeded, max fact date equals max valid source date, derived
attributes are current), and coverage (gaps, empty periods, pending reviews). Each check has a severity.
Errors fail, and warnings describe source properties.

**21. How do you reconcile source to warehouse exactly?**
Through `audit.row_disposition`: one row per raw row, with outcome `loaded`, `quarantined`,
`exact_duplicate`, `conflict_discarded`, `duplicate_of_existing` or `conflict_with_existing`. The pipeline
asserts the arithmetic during the run, and the DQ checks re-verify it independently afterwards. A test
deletes one disposition and confirms the check fails.

**22. How is the test suite organised, and why use a real database?**
103 tests. Unit tests cover extraction, cleaning, alias rules and transforms. Integration tests run on
throwaway PostgreSQL databases: dimension and fact loading, idempotency, incremental loads, rebuild,
rollback, constraints, SQL calculations, DQ, export, and headless runs of every dashboard page. A real
database is needed because the logic depends on PostgreSQL features such as `ON CONFLICT`, `RANGE`
windows, `percentile_cont` and generated columns. The SQL tests compare views with values worked out in
advance for a small synthetic dataset, e.g. a January average of 1,333.33 and a like-for-like MoM of 11.11%.

**23. How do you protect other databases on the same server?**
A guard (`assert_safe_db_name`) refuses any database name other than `agmarknet_dw` or `agmarknet_dw_*`
before connecting, creating or dropping. Tests cover it, including the neighbouring `agmarknet` database.

## Reflection

**24. What would you change for production?**
Schedule runs (cron or Airflow), host PostgreSQL with a read-only BI role, add alerting on DQ failures,
move the reference review into a small UI, and consider dbt once the SQL model layer grows. I would also
partition the fact table by year if many years of history are loaded.

**25. What was the most important judgement call?**
Not merging uncertain market renames automatically. The evidence often shows 100% identical same-day
prices, which strongly suggests one market. But a wrong merge silently corrupts every market-level metric,
while a missed merge is visible, flagged and reversible with one edit and a rebuild.
