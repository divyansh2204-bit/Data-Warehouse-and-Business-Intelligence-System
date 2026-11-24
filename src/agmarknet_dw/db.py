"""Database helpers: engines, SQL-file execution and safe create/drop of project databases."""
from __future__ import annotations

import logging
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from .config import REPO_ROOT, assert_safe_db_name, db_settings

log = logging.getLogger(__name__)

DDL_DIR = REPO_ROOT / "sql" / "ddl"


def get_engine(database: str | None = None) -> Engine:
    settings = db_settings(database)
    return sa.create_engine(settings.url(), future=True, pool_pre_ping=True)


def database_exists(name: str) -> bool:
    assert_safe_db_name(name)
    eng = sa.create_engine(db_settings(name).maintenance_url(), isolation_level="AUTOCOMMIT")
    try:
        with eng.connect() as conn:
            return conn.execute(sa.text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": name}).scalar() is not None
    finally:
        eng.dispose()


def create_database(name: str) -> bool:
    """Create a project database if missing. Returns True if it was created."""
    assert_safe_db_name(name)
    if database_exists(name):
        return False
    eng = sa.create_engine(db_settings(name).maintenance_url(), isolation_level="AUTOCOMMIT")
    try:
        with eng.connect() as conn:
            conn.execute(sa.text(f'CREATE DATABASE "{name}"'))
        log.info("Created database %s", name)
        return True
    finally:
        eng.dispose()


def drop_database(name: str) -> None:
    """Drop a project database. Only names passing assert_safe_db_name can be dropped."""
    assert_safe_db_name(name)
    eng = sa.create_engine(db_settings(name).maintenance_url(), isolation_level="AUTOCOMMIT")
    try:
        with eng.connect() as conn:
            conn.execute(sa.text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        log.info("Dropped database %s", name)
    finally:
        eng.dispose()


def run_sql_file(engine: Engine, path: Path) -> None:
    """Execute a SQL file (may contain many statements) in one transaction."""
    sql = Path(path).read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        with raw.cursor() as cur:
            cur.execute(sql)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()


def ddl_files() -> list[Path]:
    return sorted(DDL_DIR.glob("*.sql"))


def init_schema(engine: Engine) -> None:
    """Apply all DDL files in order. DDL is written to be re-runnable (IF NOT EXISTS / OR REPLACE)."""
    for f in ddl_files():
        log.info("Applying %s", f.relative_to(REPO_ROOT))
        run_sql_file(engine, f)
