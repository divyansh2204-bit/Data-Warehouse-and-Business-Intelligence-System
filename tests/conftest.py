"""Shared fixtures. Database tests use dedicated databases `agmarknet_dw_test` (read-only
fixture load) and `agmarknet_dw_test_scratch` (mutating tests). They are created and dropped
here; no other database is touched (see config.assert_safe_db_name)."""
from __future__ import annotations

import copy
import os

import pytest
import sqlalchemy as sa

from agmarknet_dw.config import load_config, test_database_name
from agmarknet_dw.db import create_database, drop_database, get_engine, init_schema
from agmarknet_dw.reference import build_all_references
from agmarknet_dw.pipeline import run_pipeline

from synthetic_data import FILE_A, write_csv

TEST_DB = test_database_name()
SCRATCH_DB = TEST_DB + "_scratch"


def _db_available() -> bool:
    try:
        create_database(TEST_DB)
        return True
    except Exception:  # pragma: no cover - only when PostgreSQL is not running
        return False


requires_db = pytest.mark.skipif(not _db_available(), reason="PostgreSQL not reachable")


def make_env(tmp_path_factory, name: str):
    """Create raw dir with FILE_A, build reference files from it, return (cfg, raw_dir)."""
    base = tmp_path_factory.mktemp(name)
    raw_dir = base / "raw"
    write_csv(raw_dir / "synthetic_a.csv", FILE_A)
    cfg = copy.deepcopy(load_config())
    ref = base / "reference"
    ref.mkdir()
    cfg["paths"].update({"raw_dir": str(raw_dir), "market_aliases": str(ref / "market_aliases.csv"),
                         "commodity_reference": str(ref / "commodity_reference.csv"),
                         "grade_reference": str(ref / "grade_reference.csv")})
    build_all_references(raw_dir, ref / "market_aliases.csv", ref / "commodity_reference.csv",
                         ref / "grade_reference.csv", cfg)
    return cfg, raw_dir


def fresh_engine(name: str):
    drop_database(name)
    create_database(name)
    eng = get_engine(name)
    init_schema(eng)
    return eng


@pytest.fixture(scope="session")
def loaded_db(tmp_path_factory):
    """Read-only database loaded once with synthetic FILE_A."""
    if not _db_available():
        pytest.skip("PostgreSQL not reachable")
    cfg, raw_dir = make_env(tmp_path_factory, "loaded")
    eng = fresh_engine(TEST_DB)
    summary = run_pipeline(eng, raw_dir=raw_dir, cfg=cfg)
    yield {"engine": eng, "cfg": cfg, "raw_dir": raw_dir, "summary": summary}
    eng.dispose()
    if not os.getenv("KEEP_TEST_DB"):
        drop_database(TEST_DB)


@pytest.fixture()
def scratch(tmp_path_factory):
    """Fresh empty schema for tests that mutate the warehouse."""
    if not _db_available():
        pytest.skip("PostgreSQL not reachable")
    cfg, raw_dir = make_env(tmp_path_factory, "scratch")
    eng = fresh_engine(SCRATCH_DB)
    yield {"engine": eng, "cfg": cfg, "raw_dir": raw_dir}
    eng.dispose()
    drop_database(SCRATCH_DB)


def scalar(engine, sql: str, **params):
    with engine.connect() as conn:
        return conn.execute(sa.text(sql), params).scalar()
