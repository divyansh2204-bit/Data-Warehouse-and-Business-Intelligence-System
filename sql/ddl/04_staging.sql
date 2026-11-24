-- STAGING layer: typed + cleaned + standardised rows of the *current* run only.
-- Truncated at the start of each run; validation outcome kept per row.
CREATE TABLE IF NOT EXISTS staging.market_price_clean (
    raw_id              bigint PRIMARY KEY,
    source_file_id      integer NOT NULL,
    source_file_order   integer NOT NULL,
    source_row_number   integer NOT NULL,
    arrival_date        date,
    state               text,
    district            text,
    market_raw          text,
    market_name         text,              -- canonical name from ref.market_alias
    market_alias_rule   text,
    commodity_code      integer,
    commodity_raw       text,
    commodity_name      text,              -- canonical name for the code
    variety             text,
    grade               text,
    min_price           numeric(12, 2),
    max_price           numeric(12, 2),
    modal_price         numeric(12, 2),
    quarantine_reason   text,              -- NULL when the row is valid
    dedup_status        text CHECK (dedup_status IN ('kept', 'exact_duplicate', 'conflict_discarded', 'quarantined'))
);
