-- ETL run log and processing statistics.
CREATE TABLE IF NOT EXISTS audit.etl_run (
    run_id            integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at        timestamptz NOT NULL DEFAULT now(),
    finished_at       timestamptz,
    status            text NOT NULL DEFAULT 'running'
                      CHECK (status IN ('running', 'success', 'no_new_data', 'failed')),
    files_seen        integer,
    files_loaded      integer,
    pipeline_version  text,
    error_message     text
);

-- One row per distinct source file content (SHA-256). The same content is never loaded twice.
CREATE TABLE IF NOT EXISTS audit.source_file (
    source_file_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    file_name         text NOT NULL,
    file_sha256       char(64) NOT NULL UNIQUE,
    size_bytes        bigint NOT NULL,
    row_count         integer NOT NULL,
    load_order        integer NOT NULL UNIQUE,     -- defines "first occurrence" across files
    run_id            integer NOT NULL REFERENCES audit.etl_run (run_id),
    loaded_at         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit.etl_step_stats (
    run_id      integer NOT NULL REFERENCES audit.etl_run (run_id),
    step_name   text NOT NULL,
    metric      text NOT NULL,
    value       bigint NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id, step_name, metric)
);

-- Rows rejected by validation (invalid dates / prices / missing required fields).
CREATE TABLE IF NOT EXISTS audit.quarantine_rows (
    quarantine_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id             integer NOT NULL REFERENCES audit.etl_run (run_id),
    raw_id             bigint NOT NULL UNIQUE,
    source_file_id     integer NOT NULL REFERENCES audit.source_file (source_file_id),
    source_row_number  integer NOT NULL,
    reason             text NOT NULL,
    arrival_date_raw   text, market_raw text, commodity_raw text, commodity_code_raw text,
    variety_raw        text, grade_raw text,
    min_price_raw      text, max_price_raw text, modal_price_raw text,
    logged_at          timestamptz NOT NULL DEFAULT now()
);

-- Every row of every conflicting duplicate group (same grain, different prices).
-- scope = 'within_batch' (both rows arrived in the same run) or 'vs_warehouse'
-- (an incoming row conflicts with a fact row loaded by an earlier run; the earlier row is kept).
CREATE TABLE IF NOT EXISTS audit.price_conflicts (
    conflict_row_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id             integer NOT NULL REFERENCES audit.etl_run (run_id),
    scope              text NOT NULL CHECK (scope IN ('within_batch', 'vs_warehouse')),
    conflict_group     integer NOT NULL,
    kept               boolean NOT NULL,
    arrival_date       date NOT NULL,
    state              text NOT NULL,
    district           text NOT NULL,
    market_name        text NOT NULL,
    market_raw         text,
    commodity_code     integer NOT NULL,
    variety            text NOT NULL,
    grade              text NOT NULL,
    min_price          numeric(12, 2),
    max_price          numeric(12, 2),
    modal_price        numeric(12, 2),
    raw_id             bigint,
    source_file_id     integer,
    source_row_number  integer,
    logged_at          timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_price_conflicts_run ON audit.price_conflicts (run_id);

-- Table row-count snapshots after each run (used to detect unexpected count changes).
CREATE TABLE IF NOT EXISTS audit.table_row_counts (
    run_id       integer NOT NULL REFERENCES audit.etl_run (run_id),
    table_name   text NOT NULL,
    row_count    bigint NOT NULL,
    captured_at  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (run_id, table_name)
);

-- Data-quality check results.
CREATE TABLE IF NOT EXISTS audit.dq_run (
    dq_run_id    integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    etl_run_id   integer REFERENCES audit.etl_run (run_id),
    checked_at   timestamptz NOT NULL DEFAULT now(),
    n_pass       integer, n_warn integer, n_fail integer
);
CREATE TABLE IF NOT EXISTS audit.dq_result (
    dq_run_id       integer NOT NULL REFERENCES audit.dq_run (dq_run_id) ON DELETE CASCADE,
    check_id        text NOT NULL,
    category        text NOT NULL,
    description     text NOT NULL,
    severity        text NOT NULL CHECK (severity IN ('error', 'warning', 'info')),
    status          text NOT NULL CHECK (status IN ('pass', 'warn', 'fail')),
    observed_value  numeric,
    expected        text,
    details         text,
    PRIMARY KEY (dq_run_id, check_id)
);

-- Outcome of every raw row (exactly one row per raw.market_price_raw row once processed).
-- Enables exact source-to-warehouse reconciliation per file.
CREATE TABLE IF NOT EXISTS audit.row_disposition (
    raw_id       bigint PRIMARY KEY,
    run_id       integer NOT NULL REFERENCES audit.etl_run (run_id),
    disposition  text NOT NULL CHECK (disposition IN (
                     'loaded', 'quarantined', 'exact_duplicate', 'conflict_discarded',
                     'duplicate_of_existing', 'conflict_with_existing'))
);
