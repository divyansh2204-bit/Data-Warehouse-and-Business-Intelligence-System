"""ETL orchestration.

    extract (new files only, by SHA-256) -> raw -> transform (clean, standardise, quarantine,
    dedup) -> staging -> dimensions -> fact -> referential-integrity checks -> statistics

All database work of one run happens in a single transaction: a failure leaves the warehouse
exactly as it was, and the run is recorded as 'failed' in audit.etl_run.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.engine import Engine

from . import __version__
from . import loaders as L
from .config import load_config, repo_path
from .extract import discover_files, read_source_csv
from .reference import load_commodity_reference, load_market_aliases, read_reference
from .transform import transform

log = logging.getLogger(__name__)


@dataclass
class RunSummary:
    run_id: int
    status: str
    files_seen: int = 0
    files_loaded: int = 0
    stats: dict[str, dict[str, int]] = field(default_factory=dict)
    integrity: dict[str, int] = field(default_factory=dict)
    row_counts: dict[str, int] = field(default_factory=dict)
    seconds: float = 0.0


def run_pipeline(engine: Engine, raw_dir: Path | None = None, rebuild: bool = False,
                 cfg: dict | None = None) -> RunSummary:
    cfg = cfg or load_config()
    paths = cfg["paths"]
    raw_dir = Path(raw_dir) if raw_dir else repo_path(paths["raw_dir"])
    t0 = time.perf_counter()
    run_id = L.start_run(engine, __version__)
    log.info("Run %d started (raw_dir=%s, rebuild=%s)", run_id, raw_dir, rebuild)
    summary = RunSummary(run_id=run_id, status="running")
    try:
        aliases = load_market_aliases(repo_path(paths["market_aliases"]))
        commodity_ref = load_commodity_reference(repo_path(paths["commodity_reference"]))
        grades = read_reference(repo_path(paths["grade_reference"]))
        files = discover_files(raw_dir, cfg["source"]["file_glob"])
        summary.files_seen = len(files)

        with engine.begin() as conn:
            conn.execute(sa.text("SET LOCAL lock_timeout = '10s'"))
            # Serialise pipeline runs on this database.
            conn.execute(sa.text("SELECT pg_advisory_xact_lock(hashtext('agmarknet_dw_pipeline'))"))
            summary.stats["reference"] = L.load_reference_tables(conn, aliases, commodity_ref, grades)

            # 1. Extract new files into the raw layer.
            known = L.loaded_hashes(conn)
            extract_stats = {"files_seen": len(files), "files_skipped_already_loaded": 0,
                             "files_loaded": 0, "raw_rows_loaded": 0}
            for sf in files:
                if sf.sha256 in known:
                    extract_stats["files_skipped_already_loaded"] += 1
                    log.info("Skip %s (content already loaded)", sf.file_name)
                    continue
                df = read_source_csv(sf.path, cfg["source"]["expected_columns"])
                fid, order = L.register_source_file(conn, run_id, sf.file_name, sf.sha256, sf.size_bytes, len(df))
                n = L.load_raw_rows(conn, run_id, fid, df)
                known.add(sf.sha256)
                extract_stats["files_loaded"] += 1
                extract_stats["raw_rows_loaded"] += n
                log.info("Loaded %s: %d raw rows (source_file_id=%d, load_order=%d)", sf.file_name, n, fid, order)
            summary.files_loaded = extract_stats["files_loaded"]
            summary.stats["extract"] = extract_stats
            L.record_stats(conn, run_id, "extract", extract_stats)

            if rebuild:
                log.warning("Rebuild requested: clearing warehouse tables and reprocessing all raw rows")
                L.truncate_warehouse(conn)
                L.record_stats(conn, run_id, "extract", {"rebuild": 1})
                raw = L.read_raw_for_processing(conn, None)
            elif summary.files_loaded:
                raw = L.read_raw_for_processing(conn, run_id)
            else:
                raw = None

            if raw is None or raw.empty:
                summary.status = "no_new_data"
                log.info("No new source data")
            else:
                # 2-4. Clean, standardise, validate, deduplicate.
                result = transform(raw, aliases, commodity_ref, cfg)
                summary.stats["transform"] = result.stats
                L.record_stats(conn, run_id, "transform", result.stats)
                # 5. Staging + audit logs.
                n_staged = L.load_staging(conn, result.staged)
                q = L.log_quarantine(conn, run_id)
                c = L.log_batch_conflicts(conn, run_id, result.conflicts)
                summary.stats["staging"] = {"rows_staged": n_staged, "quarantine_logged": q, "conflict_rows_logged": c}
                L.record_stats(conn, run_id, "staging", summary.stats["staging"])
                if n_staged != len(raw):
                    raise RuntimeError(f"Raw-to-staging reconciliation failed: raw={len(raw)} staged={n_staged}")
                # 6. Dimensions.
                summary.stats["dimensions"] = L.load_dimensions(conn)
                L.record_stats(conn, run_id, "dimensions", summary.stats["dimensions"])
                # 7. Fact.
                summary.stats["fact"] = L.load_fact(conn, run_id)
                L.record_stats(conn, run_id, "fact", summary.stats["fact"])
                L.refresh_market_attributes(conn)
                summary.status = "success"

            # 8. Referential integrity (always checked).
            summary.integrity = L.check_referential_integrity(conn)
            L.record_stats(conn, run_id, "integrity", summary.integrity)
            bad = {k: v for k, v in summary.integrity.items() if v}
            if bad:
                raise RuntimeError(f"Referential integrity violations: {bad}")
            # 9. Row-count snapshot.
            summary.row_counts = L.snapshot_row_counts(conn, run_id)

        summary.seconds = round(time.perf_counter() - t0, 2)
        L.finish_run(engine, run_id, summary.status, summary.files_seen, summary.files_loaded)
        log.info("Run %d finished: %s in %.1fs", run_id, summary.status, summary.seconds)
        return summary
    except Exception as exc:
        log.exception("Run %d failed", run_id)
        L.finish_run(engine, run_id, "failed", summary.files_seen, 0, f"{type(exc).__name__}: {exc}"[:2000])
        raise
