import json
import os
import tempfile
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path, PurePosixPath

from azure.core.exceptions import ResourceExistsError
from azure.data.tables import TableClient, UpdateMode
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient

from .config import PipelineConfig
from .pipeline import run_pipeline


MAX_AZURE_INPUT_BYTES = 10 * 1024 * 1024


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_source_name(blob_name: str) -> str:
    name = PurePosixPath(blob_name).name
    if not name or name in {".", ".."} or not name.lower().endswith(".csv"):
        raise ValueError("landing object must have a safe .csv filename")
    return name


def _clients() -> tuple[BlobServiceClient, TableClient]:
    account = os.environ["PIPELINE_STORAGE_ACCOUNT"]
    credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
    blob_service = BlobServiceClient(
        account_url=f"https://{account}.blob.core.windows.net",
        credential=credential,
    )
    table = TableClient(
        endpoint=f"https://{account}.table.core.windows.net",
        table_name=os.getenv("PIPELINE_STATE_TABLE", "pipelineState"),
        credential=credential,
    )
    return blob_service, table


def _claim(table: TableClient, checksum: str, run_id: str) -> tuple[bool, str]:
    entity = {
        "PartitionKey": "csv",
        "RowKey": checksum,
        "RunId": run_id,
        "Status": "processing",
        "StartedAt": _utc_now(),
    }
    try:
        table.create_entity(entity)
        return True, run_id
    except ResourceExistsError:
        existing = table.get_entity("csv", checksum)
        return False, str(existing.get("RunId", "unknown"))


def _set_state(table: TableClient, checksum: str, run_id: str, status: str) -> None:
    table.update_entity(
        {
            "PartitionKey": "csv",
            "RowKey": checksum,
            "RunId": run_id,
            "Status": status,
            "UpdatedAt": _utc_now(),
        },
        mode=UpdateMode.MERGE,
    )


def _upload_tree(blob_service: BlobServiceClient, run_dir: Path, run_id: str) -> None:
    mappings = {
        "trusted": os.getenv("TRUSTED_CONTAINER", "trusted"),
        "quarantine": os.getenv("QUARANTINE_CONTAINER", "quarantine"),
        "audit": os.getenv("AUDIT_CONTAINER", "audit"),
    }
    for local_root, container in mappings.items():
        root = run_dir / local_root
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file():
                relative = path.relative_to(root).as_posix()
                target = f"runs/{run_id}/{relative}"
                with path.open("rb") as handle:
                    blob_service.get_blob_client(container, target).upload_blob(
                        handle, overwrite=False
                    )


def process_landing_blob(
    payload: bytes,
    blob_name: str,
    *,
    blob_service: BlobServiceClient | None = None,
    table: TableClient | None = None,
) -> dict[str, object]:
    if not payload:
        raise ValueError("landing object is empty")
    if len(payload) > MAX_AZURE_INPUT_BYTES:
        raise ValueError("landing object exceeds the size limit")
    safe_name = _safe_source_name(blob_name)
    checksum = sha256(payload).hexdigest()
    run_id = f"run-{uuid.uuid4()}"
    if blob_service is None or table is None:
        blob_service, table = _clients()
    claimed, previous = _claim(table, checksum, run_id)
    if not claimed:
        return {
            "run_id": run_id,
            "status": "skipped_duplicate",
            "source_checksum": checksum,
            "trusted_rows": 0,
            "quarantined_rows": 0,
            "previous_run_id": previous,
        }

    try:
        with tempfile.TemporaryDirectory(prefix="p001-") as temporary:
            work = Path(temporary)
            source = work / safe_name
            source.write_bytes(payload)
            summary = run_pipeline(source, PipelineConfig(work / "output"))
            run_dir = work / "output" / "runs" / summary.run_id
            _upload_tree(blob_service, run_dir, run_id)
            cloud_summary = asdict(summary)
            cloud_summary["run_id"] = run_id
            audit = json.dumps(cloud_summary, sort_keys=True).encode("utf-8")
            blob_service.get_blob_client(
                os.getenv("AUDIT_CONTAINER", "audit"),
                f"runs/{run_id}/cloud-summary.json",
            ).upload_blob(audit, overwrite=False)
        _set_state(table, checksum, run_id, "completed")
        cloud_summary["status"] = "completed"
        return cloud_summary
    except Exception:
        _set_state(table, checksum, run_id, "failed")
        raise
