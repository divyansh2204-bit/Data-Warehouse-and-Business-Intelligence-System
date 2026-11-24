"""Idempotency, incremental loading, rebuild and failure rollback."""
import pytest
import sqlalchemy as sa

from agmarknet_dw.config import UnsafeDatabaseError, assert_safe_db_name
from agmarknet_dw.pipeline import run_pipeline
from conftest import requires_db, scalar
from synthetic_data import EXPECTED_A, EXPECTED_B, FILE_A, FILE_B, HEADER, write_csv

pytestmark = requires_db

COUNTS = """SELECT (SELECT count(*) FROM dw.fact_market_prices) || '/' || (SELECT count(*) FROM dw.dim_market)
            || '/' || (SELECT count(*) FROM raw.market_price_raw) || '/' || (SELECT count(*) FROM audit.price_conflicts)"""


def test_rerun_same_files_is_noop(scratch):
    e, cfg, raw = scratch["engine"], scratch["cfg"], scratch["raw_dir"]
    first = run_pipeline(e, raw_dir=raw, cfg=cfg)
    before = scalar(e, COUNTS)
    second = run_pipeline(e, raw_dir=raw, cfg=cfg)
    assert first.status == "success" and second.status == "no_new_data"
    assert second.stats["extract"]["files_skipped_already_loaded"] == 1
    assert scalar(e, COUNTS) == before


def test_same_content_under_new_name_is_skipped(scratch):
    e, cfg, raw = scratch["engine"], scratch["cfg"], scratch["raw_dir"]
    run_pipeline(e, raw_dir=raw, cfg=cfg)
    write_csv(raw / "renamed_copy.csv", FILE_A)
    s = run_pipeline(e, raw_dir=raw, cfg=cfg)
    assert s.status == "no_new_data"
    assert scalar(e, "SELECT count(*) FROM dw.fact_market_prices") == EXPECTED_A["fact_rows"]


def test_incremental_file_no_duplicate_facts(scratch):
    e, cfg, raw = scratch["engine"], scratch["cfg"], scratch["raw_dir"]
    run_pipeline(e, raw_dir=raw, cfg=cfg)
    write_csv(raw / "synthetic_b.csv", FILE_B)
    s = run_pipeline(e, raw_dir=raw, cfg=cfg)
    assert s.stats["extract"]["files_loaded"] == 1
    f = s.stats["fact"]
    assert f["rows_inserted"] == EXPECTED_B["loaded"]
    assert f["already_in_warehouse_identical"] == EXPECTED_B["duplicate_of_existing"]
    assert f["already_in_warehouse_conflicting"] == EXPECTED_B["conflict_with_existing"]
    assert scalar(e, "SELECT count(*) FROM dw.fact_market_prices") == EXPECTED_A["fact_rows"] + EXPECTED_B["loaded"]
    # existing (first) price retained for the conflicting row; conflict logged with both sides
    assert scalar(e, """SELECT modal_price FROM analytics.v_price_observations WHERE market_name = 'Beta'
                        AND commodity_name = 'Tomato' AND arrival_date = '2025-02-03'""") == 1500
    assert scalar(e, "SELECT count(*) FROM audit.price_conflicts WHERE scope = 'vs_warehouse'") == 2
    # 'Beta APMC' (not in the alias file) falls back to canonical 'Beta' - no new market
    assert scalar(e, "SELECT count(*) FROM dw.dim_market WHERE market_name = 'Beta'") == 1
    assert s.stats["transform"]["market_names_unmapped"] == 1
    disp = dict(e.connect().execute(sa.text("""SELECT disposition, count(*) FROM audit.row_disposition d
        JOIN raw.market_price_raw r USING (raw_id) JOIN audit.source_file s USING (source_file_id)
        WHERE s.file_name = 'synthetic_b.csv' GROUP BY 1""")).fetchall())
    assert disp == EXPECTED_B
    # and a third run is a no-op again
    assert run_pipeline(e, raw_dir=raw, cfg=cfg).status == "no_new_data"


def test_rebuild_reproduces_same_warehouse(scratch):
    e, cfg, raw = scratch["engine"], scratch["cfg"], scratch["raw_dir"]
    run_pipeline(e, raw_dir=raw, cfg=cfg)
    sig = "SELECT string_agg(concat_ws('|', date_key, market_id, commodity_id, modal_price), ',' ORDER BY 1) FROM dw.fact_market_prices"
    before = scalar(e, sig)
    s = run_pipeline(e, raw_dir=raw, cfg=cfg, rebuild=True)
    assert s.status == "success"
    assert scalar(e, sig) == before
    assert scalar(e, "SELECT count(*) FROM audit.row_disposition") == EXPECTED_A["rows"]


def test_failed_run_rolls_back(scratch):
    e, cfg, raw = scratch["engine"], scratch["cfg"], scratch["raw_dir"]
    run_pipeline(e, raw_dir=raw, cfg=cfg)
    before = scalar(e, COUNTS)
    write_csv(raw / "zz_bad.csv", [r[:-1] for r in FILE_B], header=HEADER[:-1])   # missing 'Variety'
    with pytest.raises(Exception, match="missing expected columns"):
        run_pipeline(e, raw_dir=raw, cfg=cfg)
    assert scalar(e, COUNTS) == before
    assert scalar(e, "SELECT status FROM audit.etl_run ORDER BY run_id DESC LIMIT 1") == "failed"
    assert scalar(e, "SELECT count(*) FROM audit.source_file WHERE file_name = 'zz_bad.csv'") == 0


@pytest.mark.parametrize("name", ["agmarknet", "postgres", "agmarknet_dwx", "other_agmarknet_dw"])
def test_safety_guard_refuses_other_databases(name):
    with pytest.raises(UnsafeDatabaseError):
        assert_safe_db_name(name)


def test_safety_guard_accepts_project_databases():
    assert assert_safe_db_name("agmarknet_dw") == "agmarknet_dw"
    assert assert_safe_db_name("agmarknet_dw_test") == "agmarknet_dw_test"
