-- DIMENSIONAL WAREHOUSE (star schema).
-- Fact grain: one row per (arrival date, market, commodity, variety, grade) price report.

-- Date dimension: one row per calendar day. Smart integer key YYYYMMDD.
CREATE TABLE IF NOT EXISTS dw.dim_date (
    date_key        integer PRIMARY KEY,                 -- e.g. 20260131
    full_date       date NOT NULL UNIQUE,
    year            smallint NOT NULL,
    quarter         smallint NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month           smallint NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name      text NOT NULL,
    month_short     char(3) NOT NULL,
    year_month      char(7) NOT NULL,                    -- '2026-01'
    month_start     date NOT NULL,
    iso_year        smallint NOT NULL,
    iso_week        smallint NOT NULL,
    day_of_month    smallint NOT NULL,
    day_of_week     smallint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),  -- ISO: 1 = Monday
    day_name        text NOT NULL,
    is_weekend      boolean NOT NULL,
    fiscal_year     text NOT NULL,                       -- Indian FY (Apr-Mar), e.g. 'FY2025-26'
    fiscal_quarter  smallint NOT NULL CHECK (fiscal_quarter BETWEEN 1 AND 4),
    imd_season      text NOT NULL                        -- IMD climatological season
);
CREATE INDEX IF NOT EXISTS ix_dim_date_month ON dw.dim_date (month_start);

CREATE OR REPLACE FUNCTION dw.ensure_dim_date(p_start date, p_end date)
RETURNS integer LANGUAGE sql AS $$
    WITH ins AS (
        INSERT INTO dw.dim_date
        SELECT to_char(d, 'YYYYMMDD')::int,
               d::date,
               extract(year FROM d)::smallint,
               extract(quarter FROM d)::smallint,
               extract(month FROM d)::smallint,
               trim(to_char(d, 'Month')),
               to_char(d, 'Mon'),
               to_char(d, 'YYYY-MM'),
               date_trunc('month', d)::date,
               extract(isoyear FROM d)::smallint,
               extract(week FROM d)::smallint,
               extract(day FROM d)::smallint,
               extract(isodow FROM d)::smallint,
               trim(to_char(d, 'Day')),
               extract(isodow FROM d) IN (6, 7),
               CASE WHEN extract(month FROM d) >= 4
                    THEN 'FY' || extract(year FROM d)::int || '-' || lpad(((extract(year FROM d)::int + 1) % 100)::text, 2, '0')
                    ELSE 'FY' || (extract(year FROM d)::int - 1) || '-' || lpad((extract(year FROM d)::int % 100)::text, 2, '0')
               END,
               ((extract(month FROM d)::int + 8) % 12) / 3 + 1,
               CASE WHEN extract(month FROM d) IN (1, 2) THEN 'Winter (Jan-Feb)'
                    WHEN extract(month FROM d) IN (3, 4, 5) THEN 'Pre-monsoon (Mar-May)'
                    WHEN extract(month FROM d) IN (6, 7, 8, 9) THEN 'Southwest monsoon (Jun-Sep)'
                    ELSE 'Post-monsoon (Oct-Dec)'
               END
        FROM generate_series(p_start, p_end, interval '1 day') AS g(d)
        ON CONFLICT (date_key) DO NOTHING
        RETURNING 1
    )
    SELECT count(*)::int FROM ins;
$$;

-- Market dimension. State and district are attributes of the market (spec section 15).
CREATE TABLE IF NOT EXISTS dw.dim_market (
    market_id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- surrogate key
    market_name          text NOT NULL,                                       -- canonical name
    district             text NOT NULL,
    state                text NOT NULL,
    raw_name_count       integer NOT NULL DEFAULT 1,     -- number of raw spellings mapped to it
    raw_names            text,                           -- ' | '-separated raw spellings
    needs_review         boolean NOT NULL DEFAULT false, -- a possible merge with another market is pending review
    review_candidates    text,
    first_report_date    date,
    last_report_date     date,
    created_at           timestamptz NOT NULL DEFAULT now(),
    updated_at           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_dim_market_nk UNIQUE (state, district, market_name)
);

CREATE TABLE IF NOT EXISTS dw.dim_commodity (
    commodity_id           integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    commodity_code         integer NOT NULL UNIQUE,     -- Agmarknet natural key
    commodity_name         text NOT NULL,               -- standardised by code
    commodity_group        text NOT NULL,
    price_unit             text NOT NULL CHECK (price_unit IN ('Rs/quintal', 'Rs/head', 'Unverified')),
    unit_confidence        text,
    is_quintal_comparable  boolean NOT NULL,            -- only these may be compared on a Rs/quintal basis
    name_variants          text,
    created_at             timestamptz NOT NULL DEFAULT now(),
    updated_at             timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS dw.dim_variety (
    variety_id     integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    variety_name   text NOT NULL UNIQUE,
    is_generic     boolean NOT NULL DEFAULT false       -- 'Other' / 'Unknown' carry no variety information
);

CREATE TABLE IF NOT EXISTS dw.dim_grade (
    grade_id           smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    grade_name         text NOT NULL UNIQUE,
    grade_description  text NOT NULL,
    grade_type         text NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.fact_market_prices (
    price_fact_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_key           integer  NOT NULL REFERENCES dw.dim_date (date_key),
    market_id          integer  NOT NULL REFERENCES dw.dim_market (market_id),
    commodity_id       integer  NOT NULL REFERENCES dw.dim_commodity (commodity_id),
    variety_id         integer  NOT NULL REFERENCES dw.dim_variety (variety_id),
    grade_id           smallint NOT NULL REFERENCES dw.dim_grade (grade_id),
    min_price          numeric(12, 2) NOT NULL,
    max_price          numeric(12, 2) NOT NULL,
    modal_price        numeric(12, 2) NOT NULL,
    price_spread       numeric(12, 2) GENERATED ALWAYS AS (max_price - min_price) STORED,
    -- lineage
    source_file_id     integer NOT NULL REFERENCES audit.source_file (source_file_id),
    source_row_number  integer NOT NULL,
    raw_id             bigint  NOT NULL UNIQUE,
    run_id             integer NOT NULL REFERENCES audit.etl_run (run_id),
    loaded_at          timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_fact_grain UNIQUE (date_key, market_id, commodity_id, variety_id, grade_id),
    CONSTRAINT ck_fact_prices_positive CHECK (min_price > 0 AND max_price > 0 AND modal_price > 0),
    CONSTRAINT ck_fact_price_order CHECK (min_price <= modal_price AND modal_price <= max_price)
);
CREATE INDEX IF NOT EXISTS ix_fact_commodity_date ON dw.fact_market_prices (commodity_id, date_key);
CREATE INDEX IF NOT EXISTS ix_fact_market_date    ON dw.fact_market_prices (market_id, date_key);
CREATE INDEX IF NOT EXISTS ix_fact_variety        ON dw.fact_market_prices (variety_id);
CREATE INDEX IF NOT EXISTS ix_fact_grade          ON dw.fact_market_prices (grade_id);
CREATE INDEX IF NOT EXISTS ix_fact_run            ON dw.fact_market_prices (run_id);
