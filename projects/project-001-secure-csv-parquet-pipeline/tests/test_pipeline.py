import json
import sqlite3
import threading
from pathlib import Path

import pyarrow.dataset as ds
import pytest

from src.config import PipelineConfig
from src.normalizer import HeaderError
from src.pipeline import run_pipeline
from src.security import SecurityError
from src.validator import RowValidationError


def write_csv(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_valid_and_invalid_rows_reconcile(tmp_path: Path) -> None:
    source = write_csv(tmp_path / "visits.csv", "patient_id,visit_date,total_cost,facility_id,record_owner\nP-1001,2026-08-02,550.00,HOUSTON-01,Billing\nP-1002,not-a-date,700,HOUSTON-01,Billing\n")
    output = tmp_path / "output"
    result = run_pipeline(source, PipelineConfig(output))
    assert result.input_rows == result.trusted_rows + result.quarantined_rows
    assert (result.trusted_rows, result.quarantined_rows) == (1, 1)
    run_dir = output / "runs" / result.run_id
    table = ds.dataset(run_dir / "trusted", format="parquet", partitioning="hive").to_table()
    assert table.num_rows == 1
    quarantine = json.loads((run_dir / "quarantine" / "records.json").read_text())
    assert quarantine[0]["error_code"] == "INVALID_DATE"
    assert quarantine[0]["record"]["patient_id"] == "P-1002"
    audit = (run_dir / "audit" / "summary.json").read_text()
    assert "P-1002" not in audit
    assert "visits.csv" not in audit


def test_duplicate_file_is_skipped_across_runs(tmp_path: Path) -> None:
    source = write_csv(tmp_path / "visits.csv", "patient_id,visit_date,total_cost,facility_id,record_owner\nP-1001,2026-08-02,10,HOUSTON-01,billing\n")
    config = PipelineConfig(tmp_path / "output")
    first = run_pipeline(source, config)
    second = run_pipeline(source, config)
    assert first.status == "completed"
    assert second.status == "skipped_duplicate"
    assert second.previous_run_id == first.run_id


def test_normalized_header_collision_is_rejected(tmp_path: Path) -> None:
    source = write_csv(tmp_path / "visits.csv", "Patient ID, patient_id ,visit_date,total_cost,facility_id,record_owner\nP-1,P-2,2026-08-02,10,HOUSTON-01,billing\n")
    with pytest.raises(HeaderError, match="collision"):
        run_pipeline(source, PipelineConfig(tmp_path / "output"))


def test_negative_cost_is_quarantined(tmp_path: Path) -> None:
    source = write_csv(tmp_path / "visits.csv", "patient_id,visit_date,total_cost,facility_id,record_owner\nP-1001,2026-08-02,-1,HOUSTON-01,billing\n")
    result = run_pipeline(source, PipelineConfig(tmp_path / "output"))
    assert result.trusted_rows == 0
    assert result.quarantined_rows == 1


def test_missing_required_column_rejects_entire_file(tmp_path: Path) -> None:
    source = write_csv(
        tmp_path / "visits.csv",
        "patient_id,visit_date,total_cost,facility_id\nP-1,2026-08-02,10,HOUSTON-01\n",
    )
    with pytest.raises(RowValidationError, match="missing required columns"):
        run_pipeline(source, PipelineConfig(tmp_path / "output"))


def test_unexpected_column_rejects_entire_file(tmp_path: Path) -> None:
    source = write_csv(
        tmp_path / "visits.csv",
        "patient_id,visit_date,total_cost,facility_id,record_owner,secret_note\nP-1,2026-08-02,10,HOUSTON-01,billing,x\n",
    )
    with pytest.raises(RowValidationError, match="unexpected columns"):
        run_pipeline(source, PipelineConfig(tmp_path / "output"))


def test_symbolic_link_source_is_rejected(tmp_path: Path) -> None:
    target = write_csv(tmp_path / "real.csv", "x\n1\n")
    link = tmp_path / "link.csv"
    link.symlink_to(target)
    with pytest.raises(SecurityError, match="symbolic link"):
        run_pipeline(link, PipelineConfig(tmp_path / "output"))


def test_binary_nul_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "visits.csv"
    source.write_bytes(b"patient_id\x00,visit_date\n")
    with pytest.raises(SecurityError, match="NUL"):
        run_pipeline(source, PipelineConfig(tmp_path / "output"))


def test_excessive_columns_are_rejected(tmp_path: Path) -> None:
    headers = ",".join(f"c{i}" for i in range(33))
    source = write_csv(tmp_path / "visits.csv", headers + "\n" + ",".join("x" for _ in range(33)) + "\n")
    with pytest.raises(HeaderError, match="column limit"):
        run_pipeline(source, PipelineConfig(tmp_path / "output"))


def test_excessive_field_is_rejected_by_parser(tmp_path: Path) -> None:
    source = write_csv(
        tmp_path / "visits.csv",
        "patient_id,visit_date,total_cost,facility_id,record_owner\n" + "X" * 1001 + ",2026-08-02,10,HOUSTON-01,billing\n",
    )
    with pytest.raises(Exception, match="field larger than field limit"):
        run_pipeline(source, PipelineConfig(tmp_path / "output"))


def test_failed_run_is_recorded_and_can_be_retried(tmp_path: Path) -> None:
    source = write_csv(tmp_path / "visits.csv", "wrong\nvalue\n")
    config = PipelineConfig(tmp_path / "output")
    with pytest.raises(RowValidationError):
        run_pipeline(source, config)
    with sqlite3.connect(config.state_db) as connection:
        assert connection.execute("SELECT status FROM file_runs").fetchone()[0] == "failed"
    with pytest.raises(RowValidationError):
        run_pipeline(source, config)


def test_concurrent_duplicate_has_one_publisher(tmp_path: Path) -> None:
    source = write_csv(
        tmp_path / "visits.csv",
        "patient_id,visit_date,total_cost,facility_id,record_owner\nP-1,2026-08-02,10,HOUSTON-01,billing\n",
    )
    config = PipelineConfig(tmp_path / "output")
    results = []
    failures = []

    def worker() -> None:
        try:
            results.append(run_pipeline(source, config))
        except Exception as exc:  # pragma: no cover - diagnostic capture
            failures.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not failures
    assert sum(result.status == "completed" for result in results) == 1
    assert sum(result.status.startswith("skipped_") for result in results) == 1
    assert len(list(config.runs_dir.iterdir())) == 1
