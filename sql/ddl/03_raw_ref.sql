-- RAW layer: every source CSV line, stored as text exactly as received (no cleaning).
CREATE TABLE IF NOT EXISTS raw.market_price_raw (
    raw_id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_file_id      integer NOT NULL REFERENCES audit.source_file (source_file_id),
    source_row_number   integer NOT NULL,
    run_id              integer NOT NULL REFERENCES audit.etl_run (run_id),
    arrival_date        text,
    commodity           text,
    commodity_code      text,
    district            text,
    grade               text,
    market              text,
    max_price           text,
    min_price           text,
    modal_price         text,
    state               text,
    variety             text,
    loaded_at           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_raw_file_row UNIQUE (source_file_id, source_row_number)
);
CREATE INDEX IF NOT EXISTS ix_raw_run ON raw.market_price_raw (run_id);

-- REF layer: reviewed reference files from data/reference/, reloaded on every run.
CREATE TABLE IF NOT EXISTS ref.market_alias (
    district         text NOT NULL,
    raw_name         text NOT NULL,          -- whitespace-normalised raw market name
    canonical_name   text NOT NULL,
    state            text NOT NULL,
    rule             text NOT NULL,
    confidence       text,
    review_flag      text,
    candidate_match  text,
    notes            text,
    PRIMARY KEY (district, raw_name)
);

CREATE TABLE IF NOT EXISTS ref.commodity (
    commodity_code        integer PRIMARY KEY,
    canonical_name        text NOT NULL,
    name_variants         text,
    price_unit            text NOT NULL CHECK (price_unit IN ('Rs/quintal', 'Rs/head', 'Unverified')),
    unit_confidence       text,
    is_quintal_comparable boolean NOT NULL,
    commodity_group       text NOT NULL,
    unit_notes            text
);

CREATE TABLE IF NOT EXISTS ref.grade (
    grade_name         text PRIMARY KEY,
    grade_description  text NOT NULL,
    grade_type         text NOT NULL
);
