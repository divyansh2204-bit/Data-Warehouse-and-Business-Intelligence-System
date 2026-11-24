"""Dimension loading, fact loading, referential integrity (synthetic data, test database)."""
from conftest import requires_db, scalar
from synthetic_data import EXPECTED_A

pytestmark = requires_db


def test_run_summary(loaded_db):
    s = loaded_db["summary"]
    assert s.status == "success"
    t = s.stats["transform"]
    assert t["rows_in"] == EXPECTED_A["rows"]
    assert t["quarantined"] == EXPECTED_A["quarantined"]
    assert t["exact_duplicates_dropped"] == EXPECTED_A["exact_duplicates"]
    assert t["conflict_rows_discarded"] == EXPECTED_A["conflicts_discarded"]
    assert s.stats["fact"]["rows_inserted"] == EXPECTED_A["fact_rows"]


def test_dimension_contents(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, "SELECT count(*) FROM dw.dim_market") == EXPECTED_A["markets"]
    assert scalar(e, "SELECT string_agg(market_name, ',' ORDER BY market_name) FROM dw.dim_market") == \
        "Alpha,Beta,Delta,Omega,Omegaa"
    assert scalar(e, "SELECT raw_name_count FROM dw.dim_market WHERE market_name = 'Alpha'") == 3
    assert scalar(e, "SELECT needs_review FROM dw.dim_market WHERE market_name = 'Omegaa'") is True
    assert scalar(e, "SELECT needs_review FROM dw.dim_market WHERE market_name = 'Alpha'") is False
    assert scalar(e, "SELECT count(*) FROM dw.dim_commodity") == EXPECTED_A["commodities"]
    assert scalar(e, "SELECT commodity_name FROM dw.dim_commodity WHERE commodity_code = 23") == "Onion"
    assert scalar(e, "SELECT price_unit FROM dw.dim_commodity WHERE commodity_code = 212") == "Rs/head"
    assert scalar(e, "SELECT is_generic FROM dw.dim_variety WHERE variety_name = 'Unknown'") is True
    assert scalar(e, "SELECT grade_description FROM dw.dim_grade WHERE grade_name = 'FAQ'") == "Fair Average Quality"


def test_dim_date_full_years(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, "SELECT count(*) FROM dw.dim_date") == 365
    row = "SELECT fiscal_year || '|' || fiscal_quarter || '|' || day_name || '|' || imd_season FROM dw.dim_date WHERE full_date = '2025-04-01'"
    assert scalar(e, row) == "FY2025-26|1|Tuesday|Pre-monsoon (Mar-May)"
    assert scalar(e, "SELECT fiscal_year FROM dw.dim_date WHERE full_date = '2025-03-31'") == "FY2024-25"


def test_fact_rows_and_lineage(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, "SELECT count(*) FROM dw.fact_market_prices") == EXPECTED_A["fact_rows"]
    # First occurrence kept for the conflicting Beta/Tomato/2025-01-01 group.
    assert scalar(e, """SELECT modal_price FROM analytics.v_price_observations
                        WHERE market_name = 'Beta' AND commodity_name = 'Tomato' AND arrival_date = '2025-01-01'""") == 1400
    assert scalar(e, "SELECT count(*) FROM dw.fact_market_prices f JOIN raw.market_price_raw r USING (raw_id)") == 16
    assert scalar(e, "SELECT min(price_spread) FROM dw.fact_market_prices") >= 0


def test_audit_logs(loaded_db):
    e = loaded_db["engine"]
    assert scalar(e, "SELECT count(*) FROM audit.quarantine_rows") == 6
    assert scalar(e, "SELECT count(*) FROM audit.price_conflicts") == 2
    assert scalar(e, "SELECT count(*) FROM audit.price_conflicts WHERE kept") == 1
    assert scalar(e, "SELECT count(*) FROM audit.row_disposition") == 24


def test_referential_integrity(loaded_db):
    assert all(v == 0 for v in loaded_db["summary"].integrity.values())
    e = loaded_db["engine"]
    for dim, key in [("dim_date", "date_key"), ("dim_market", "market_id"), ("dim_commodity", "commodity_id"),
                     ("dim_variety", "variety_id"), ("dim_grade", "grade_id")]:
        assert scalar(e, f"""SELECT count(*) FROM dw.fact_market_prices f
                             LEFT JOIN dw.{dim} d USING ({key}) WHERE d.{key} IS NULL""") == 0


def test_constraints_reject_bad_rows(loaded_db):
    import pytest
    import sqlalchemy as sa
    e = loaded_db["engine"]
    with pytest.raises(sa.exc.IntegrityError):
        with e.begin() as conn:   # duplicate grain
            conn.execute(sa.text("""INSERT INTO dw.fact_market_prices (date_key, market_id, commodity_id, variety_id,
                grade_id, min_price, max_price, modal_price, source_file_id, source_row_number, raw_id, run_id)
                SELECT date_key, market_id, commodity_id, variety_id, grade_id, min_price, max_price, modal_price,
                       source_file_id, source_row_number, -1, run_id FROM dw.fact_market_prices LIMIT 1"""))
    with pytest.raises(sa.exc.IntegrityError):
        with e.begin() as conn:   # modal outside [min, max]
            conn.execute(sa.text("""UPDATE dw.fact_market_prices SET modal_price = max_price + 1
                                    WHERE price_fact_id = (SELECT min(price_fact_id) FROM dw.fact_market_prices)"""))
    with pytest.raises(sa.exc.IntegrityError):
        with e.begin() as conn:   # orphan foreign key
            conn.execute(sa.text("UPDATE dw.fact_market_prices SET market_id = 999999 WHERE price_fact_id = 1"))
