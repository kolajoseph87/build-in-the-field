import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ClaimResult:
    status: str
    run_id: str


def initialize(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS file_runs (
                   checksum TEXT PRIMARY KEY,
                   run_id TEXT NOT NULL,
                   status TEXT NOT NULL CHECK(status IN ('processing', 'completed', 'failed')),
                   started_at TEXT NOT NULL,
                   completed_at TEXT,
                   failure_code TEXT
               )"""
        )
        connection.commit()


def claim_run(db_path: Path, checksum: str, run_id: str, started_at: str) -> ClaimResult:
    """Atomically claim a checksum so concurrent workers cannot both publish it."""
    with closing(sqlite3.connect(db_path, timeout=30, isolation_level=None)) as connection:
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT run_id, status FROM file_runs WHERE checksum = ?", (checksum,)
        ).fetchone()
        if row and row[1] == "completed":
            connection.commit()
            return ClaimResult("duplicate", str(row[0]))
        if row and row[1] == "processing":
            connection.commit()
            return ClaimResult("in_progress", str(row[0]))
        if row:
            connection.execute(
                "UPDATE file_runs SET run_id=?, status='processing', started_at=?, completed_at=NULL, failure_code=NULL WHERE checksum=?",
                (run_id, started_at, checksum),
            )
        else:
            connection.execute(
                "INSERT INTO file_runs(checksum, run_id, status, started_at) VALUES (?, ?, 'processing', ?)",
                (checksum, run_id, started_at),
            )
        connection.commit()
    return ClaimResult("claimed", run_id)


def mark_completed(db_path: Path, checksum: str, run_id: str, completed_at: str) -> None:
    with closing(sqlite3.connect(db_path)) as connection:
        cursor = connection.execute(
            "UPDATE file_runs SET status='completed', completed_at=? WHERE checksum=? AND run_id=? AND status='processing'",
            (completed_at, checksum, run_id),
        )
        if cursor.rowcount != 1:
            raise RuntimeError("run completion did not match the active claim")
        connection.commit()


def mark_failed(db_path: Path, checksum: str, run_id: str, failure_code: str) -> None:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            "UPDATE file_runs SET status='failed', failure_code=? WHERE checksum=? AND run_id=? AND status='processing'",
            (failure_code, checksum, run_id),
        )
        connection.commit()
