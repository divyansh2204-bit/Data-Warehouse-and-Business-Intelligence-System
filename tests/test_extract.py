import pytest

from agmarknet_dw.extract import SourceFileError, discover_files, file_sha256, read_all, read_source_csv
from synthetic_data import FILE_A, HEADER, write_csv


def test_discover_files_sorted_with_hashes(tmp_path):
    write_csv(tmp_path / "b.csv", FILE_A[:2])
    write_csv(tmp_path / "a.csv", FILE_A[:3])
    (tmp_path / ".hidden.csv").write_text("x")
    files = discover_files(tmp_path)
    assert [f.file_name for f in files] == ["a.csv", "b.csv"]
    assert all(len(f.sha256) == 64 for f in files)
    assert files[0].sha256 != files[1].sha256


def test_hash_is_content_based(tmp_path):
    p1 = write_csv(tmp_path / "x.csv", FILE_A[:2])
    p2 = write_csv(tmp_path / "y.csv", FILE_A[:2])
    assert file_sha256(p1) == file_sha256(p2)


def test_read_source_csv_keeps_text_and_row_numbers(tmp_path):
    p = write_csv(tmp_path / "a.csv", FILE_A)
    df = read_source_csv(p, HEADER)
    assert len(df) == len(FILE_A)
    assert df["source_row_number"].tolist() == list(range(1, len(FILE_A) + 1))
    assert df.loc[5, "Market"] == "APMC Alpha "          # raw value untouched (trailing space kept)
    assert df.loc[16, "Min_Price"] == "abc"              # no type coercion at extraction
    assert (df.dtypes[HEADER] == object).all() or all(str(t).startswith("str") for t in df.dtypes[HEADER])


def test_read_source_csv_handles_bom_and_header_spaces(tmp_path):
    p = tmp_path / "bom.csv"
    p.write_text("﻿" + ",".join(f" {h} " for h in HEADER) + "\n" + ",".join(FILE_A[0]) + "\n", encoding="utf-8")
    df = read_source_csv(p, HEADER)
    assert df.loc[0, "Arrival_Date"] == "01/01/2025"


def test_missing_column_raises(tmp_path):
    p = write_csv(tmp_path / "bad.csv", [r[:-1] for r in FILE_A[:2]], header=HEADER[:-1])
    with pytest.raises(SourceFileError, match="missing expected columns"):
        read_source_csv(p, HEADER)


def test_read_all_requires_files(tmp_path):
    with pytest.raises(SourceFileError):
        read_all(tmp_path, HEADER)
