from agmarknet_dw.quality import render_report, run_checks, store_results
from conftest import requires_db, scalar

pytestmark = requires_db


def test_quality_checks_have_no_failures(loaded_db, tmp_path):
    e = loaded_db["engine"]
    results = run_checks(e, loaded_db["cfg"])
    ids = {r.check_id for r in results}
    for required in ["UNQ_FACT_GRAIN", "NULL_FACT_REQUIRED", "VAL_DATE_RANGE", "VAL_PRICE_ORDER", "FK_FACT_ORPHAN_MARKET",
                     "REC_EVERY_RAW_ROW_ACCOUNTED", "REC_LOADED_EQUALS_FACT", "RC_FACT_DELTA_MATCHES_INSERTS",
                     "REF_LAST_RUN_OK", "REF_MAX_DATE_MATCHES_SOURCE"]:
        assert required in ids
    fails = [r for r in results if r.status == "fail"]
    assert not fails, fails
    by = {r.check_id: r for r in results}
    assert by["COV_MARKETS_NEED_REVIEW"].status == "warn"           # Omega/Omegaa pending review
    assert by["VAL_QUARANTINED_ROWS"].observed_value == 6
    dq_run = store_results(e, results)
    assert scalar(e, "SELECT count(*) FROM audit.dq_result WHERE dq_run_id = :d", d=dq_run) == len(results)
    out = tmp_path / "dq.md"
    render_report(results, e, out)
    assert "Data quality report" in out.read_text()


def test_quality_detects_injected_defect(scratch):
    """A fact row with no disposition breaks reconciliation -> the check must fail."""
    import sqlalchemy as sa
    from agmarknet_dw.pipeline import run_pipeline
    e = scratch["engine"]
    run_pipeline(e, raw_dir=scratch["raw_dir"], cfg=scratch["cfg"])
    with e.begin() as conn:
        conn.execute(sa.text("DELETE FROM audit.row_disposition WHERE raw_id = (SELECT min(raw_id) FROM dw.fact_market_prices)"))
    by = {r.check_id: r for r in run_checks(e, scratch["cfg"])}
    assert by["REC_EVERY_RAW_ROW_ACCOUNTED"].status == "fail"
    assert by["REC_LOADED_EQUALS_FACT"].status == "fail"
