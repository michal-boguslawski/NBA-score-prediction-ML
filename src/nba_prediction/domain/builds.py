from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BuildInfo:  # what the pipeline knows, pre-write
    version_id: str
    input_refs: list[str]
    transform: str
    valid_rows: int
    rejected_rows: int


@dataclass(frozen=True)
class BuildRecord:  # the complete catalog row
    table_name: str
    schema_version: str | None
    build: BuildInfo  # or flattened — taste
    started_at_utc: datetime
    finished_at_utc: datetime
    file_path: str
    sha256: str | None
    n_rows: int
