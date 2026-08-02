from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PipelineConfig:
    output_dir: Path
    max_file_bytes: int = 10 * 1024 * 1024
    max_rows: int = 100_000
    max_field_length: int = 1_000
    max_columns: int = 32
    max_header_length: int = 128

    @property
    def runs_dir(self) -> Path:
        return self.output_dir / "runs"

    @property
    def staging_dir(self) -> Path:
        return self.output_dir / ".staging"

    @property
    def state_db(self) -> Path:
        return self.output_dir / "pipeline-state.db"
