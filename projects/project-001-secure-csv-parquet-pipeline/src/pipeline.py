import argparse
import csv
import json
import os
import shutil
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .config import PipelineConfig
from .normalizer import normalize_headers
from .security import file_checksum, validate_source
from .state import claim_run, initialize, mark_completed, mark_failed
from .validator import RowValidationError, validate_row, validate_schema


@dataclass(frozen=True)
class RunSummary:
    run_id: str
    status: str
    source_name_hash: str
    source_checksum: str
    input_rows: int
    trusted_rows: int
    quarantined_rows: int
    started_at: str
    completed_at: str
    previous_run_id: str | None = None


def _safe_write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def _source_name_hash(name: str) -> str:
    from hashlib import sha256

    return sha256(name.encode("utf-8")).hexdigest()


def run_pipeline(source: Path, config: PipelineConfig) -> RunSummary:
    validate_source(source, config.max_file_bytes)
    checksum = file_checksum(source)
    initialize(config.state_db)
    now = datetime.now(timezone.utc).isoformat()
    proposed_run_id = f"run-{uuid.uuid4()}"
    claim = claim_run(config.state_db, checksum, proposed_run_id, now)
    if claim.status != "claimed":
        return RunSummary(
            run_id=f"run-{uuid.uuid4()}",
            status="skipped_duplicate" if claim.status == "duplicate" else "skipped_in_progress",
            source_name_hash=_source_name_hash(source.name),
            source_checksum=checksum, input_rows=0, trusted_rows=0, quarantined_rows=0,
            started_at=now, completed_at=now, previous_run_id=claim.run_id,
        )

    run_id = claim.run_id
    trusted: list[dict[str, object]] = []
    quarantined: list[dict[str, object]] = []
    stage = config.staging_dir / run_id
    published = config.runs_dir / run_id
    try:
        csv.field_size_limit(config.max_field_length)
        with source.open("r", encoding="utf-8-sig", errors="strict", newline="") as handle:
            reader = csv.reader(handle, strict=True)
            raw_headers = next(reader, None)
            headers = normalize_headers(
                raw_headers or [],
                max_columns=config.max_columns,
                max_header_length=config.max_header_length,
            )
            validate_schema(headers)
            for row_number, values in enumerate(reader, start=2):
                if row_number - 1 > config.max_rows:
                    raise ValueError("source exceeds the configured row limit")
                if len(values) != len(headers):
                    quarantined.append({
                        "run_id": run_id, "row_number": row_number,
                        "error_code": "COLUMN_COUNT_MISMATCH", "field": "",
                        "error_message": "row column count does not match header",
                        "record": values,
                        "quarantined_at": datetime.now(timezone.utc).isoformat(),
                    })
                    continue
                row = dict(zip(headers, values, strict=True))
                try:
                    trusted.append(validate_row(row, config.max_field_length).as_parquet_row())
                except RowValidationError as exc:
                    quarantined.append({
                        "run_id": run_id, "row_number": row_number,
                        "error_code": exc.code, "field": exc.field,
                        "error_message": str(exc), "record": row,
                        "quarantined_at": datetime.now(timezone.utc).isoformat(),
                    })

        if stage.exists():
            shutil.rmtree(stage)
        stage.mkdir(parents=True, exist_ok=False)
        if trusted:
            table = pa.Table.from_pylist(trusted)
            pq.write_to_dataset(
                table, root_path=str(stage / "trusted"),
                partition_cols=["year", "month", "day"],
                basename_template="part-{i}.parquet",
            )
        _safe_write_json(stage / "quarantine" / "records.json", quarantined)
        completed = datetime.now(timezone.utc).isoformat()
        summary = RunSummary(
            run_id, "completed", _source_name_hash(source.name), checksum,
            len(trusted) + len(quarantined), len(trusted), len(quarantined), now, completed,
        )
        _safe_write_json(stage / "audit" / "summary.json", asdict(summary))
        config.runs_dir.mkdir(parents=True, exist_ok=True)
        os.replace(stage, published)
        mark_completed(config.state_db, checksum, run_id, completed)
        return summary
    except Exception as exc:
        if stage.exists():
            shutil.rmtree(stage)
        mark_failed(config.state_db, checksum, run_id, type(exc).__name__)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Securely convert hospital CSV data to partitioned Parquet")
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    args = parser.parse_args()
    print(json.dumps(asdict(run_pipeline(args.source, PipelineConfig(args.output_dir))), indent=2))


if __name__ == "__main__":
    main()
