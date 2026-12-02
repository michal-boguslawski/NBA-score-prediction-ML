from dataclasses import dataclass


@dataclass(frozen=True)
class BuildInfo:  # what the pipeline knows, pre-write
    version_id: str
    input_refs: list[str]
    transform: str


@dataclass(frozen=True)
class BuildRecord:  # the complete catalog row
    table_name: str
    schema_version: str
    build: BuildInfo  # or flattened — taste
    started_at_utc: str
    finished_at_utc: str
    file_path: str
    sha256: str | None
    n_rows: int
