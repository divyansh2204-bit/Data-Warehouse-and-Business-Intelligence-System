-- Layered schemas. Raw source data is kept separate from the analytical model.
CREATE SCHEMA IF NOT EXISTS raw;        -- source rows exactly as received (text), one row per CSV line
CREATE SCHEMA IF NOT EXISTS ref;        -- reviewed reference data (market aliases, commodity units, grades)
CREATE SCHEMA IF NOT EXISTS staging;    -- typed, cleaned, standardised rows of the current run
CREATE SCHEMA IF NOT EXISTS dw;         -- dimensional warehouse (star schema)
CREATE SCHEMA IF NOT EXISTS analytics;  -- reusable analytical views for BI tools
CREATE SCHEMA IF NOT EXISTS audit;      -- run log, processing statistics, quarantine, conflicts, DQ results
