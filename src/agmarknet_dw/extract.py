"""Extraction: discover source CSV files, fingerprint them and read them as raw text."""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)


class SourceFileError(ValueError):
    """Raised when a source file cannot be read or does not match the expected layout."""


@dataclass(frozen=True)
class SourceFile:
    path: Path
    file_name: str
    sha256: str
    size_bytes: int


def file_sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while block := fh.read(chunk):
            h.update(block)
    return h.hexdigest()


def discover_files(raw_dir: Path, pattern: str = "*.csv") -> list[SourceFile]:
    """List source files in a stable (alphabetical) order. Order defines 'first occurrence'."""
    raw_dir = Path(raw_dir)
    if not raw_dir.is_dir():
        raise SourceFileError(f"Raw data directory not found: {raw_dir}")
    files = sorted(p for p in raw_dir.glob(pattern) if p.is_file() and not p.name.startswith("."))
    return [SourceFile(p, p.name, file_sha256(p), p.stat().st_size) for p in files]


def read_source_csv(path: Path, expected_columns: list[str]) -> pd.DataFrame:
    """Read a CSV with every column as text (no type inference, no NA conversion).

    Adds `source_row_number` (1-based data row number, header excluded).
    """
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except UnicodeDecodeError:
        log.warning("%s is not UTF-8; retrying as latin-1", path)
        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="latin-1")
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
        raise SourceFileError(f"Cannot parse {path}: {exc}") from exc

    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in expected_columns if c not in df.columns]
    if missing:
        raise SourceFileError(f"{Path(path).name}: missing expected columns {missing}; found {list(df.columns)}")
    extra = [c for c in df.columns if c not in expected_columns]
    if extra:
        log.warning("%s: ignoring unexpected columns %s", Path(path).name, extra)
    df = df[expected_columns].copy()
    df.insert(0, "source_row_number", range(1, len(df) + 1))
    return df


def read_all(raw_dir: Path, expected_columns: list[str], pattern: str = "*.csv") -> pd.DataFrame:
    """Convenience for profiling / reference building: all files concatenated with `source_file`."""
    frames = []
    for sf in discover_files(raw_dir, pattern):
        d = read_source_csv(sf.path, expected_columns)
        d.insert(0, "source_file", sf.file_name)
        frames.append(d)
    if not frames:
        raise SourceFileError(f"No source files matching {pattern} in {raw_dir}")
    return pd.concat(frames, ignore_index=True)
