import json

from src.azure_pipeline import process_landing_blob


CSV = (
    b"patient_id,visit_date,total_cost,facility_id,record_owner\n"
    b"P-1001,2026-08-02,10,HOUSTON-01,billing\n"
    b"P-1002,bad-date,20,HOUSTON-01,billing\n"
)


class FakeBlob:
    def __init__(self, values, container, name):
        self.values = values
        self.key = (container, name)

    def upload_blob(self, data, overwrite=False):
        assert overwrite is False
        assert self.key not in self.values
        self.values[self.key] = data.read() if hasattr(data, "read") else bytes(data)


class FakeBlobService:
    def __init__(self):
        self.values = {}

    def get_blob_client(self, container, name):
        return FakeBlob(self.values, container, name)


class FakeTable:
    def __init__(self):
        self.values = {}

    def create_entity(self, entity):
        from azure.core.exceptions import ResourceExistsError

        key = (entity["PartitionKey"], entity["RowKey"])
        if key in self.values:
            raise ResourceExistsError("duplicate")
        self.values[key] = dict(entity)

    def get_entity(self, partition_key, row_key):
        return self.values[(partition_key, row_key)]

    def update_entity(self, entity, mode):
        key = (entity["PartitionKey"], entity["RowKey"])
        self.values[key].update(entity)


def test_cloud_pipeline_publishes_trusted_quarantine_and_safe_audit():
    blobs = FakeBlobService()
    table = FakeTable()
    result = process_landing_blob(CSV, "folder/visits.csv", blob_service=blobs, table=table)
    assert result["status"] == "completed"
    assert result["trusted_rows"] == 1
    assert result["quarantined_rows"] == 1
    containers = {key[0] for key in blobs.values}
    assert {"trusted", "quarantine", "audit"} <= containers
    cloud_audit = next(
        value for (container, name), value in blobs.values.items()
        if container == "audit" and name.endswith("cloud-summary.json")
    )
    assert "P-1001" not in cloud_audit.decode()
    assert json.loads(cloud_audit)["source_name_hash"]


def test_cloud_duplicate_is_skipped():
    blobs = FakeBlobService()
    table = FakeTable()
    first = process_landing_blob(CSV, "visits.csv", blob_service=blobs, table=table)
    second = process_landing_blob(CSV, "visits.csv", blob_service=blobs, table=table)
    assert first["status"] == "completed"
    assert second["status"] == "skipped_duplicate"
    assert second["previous_run_id"] == first["run_id"]


def test_non_csv_blob_is_rejected():
    try:
        process_landing_blob(b"safe", "note.txt", blob_service=FakeBlobService(), table=FakeTable())
    except ValueError as exc:
        assert ".csv" in str(exc)
    else:
        raise AssertionError("non-CSV input was accepted")
