from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Self


@dataclass(frozen=True)
class IngestionResult:
    file_path: str | None
    file_size: float | None
    sha256: str | None
    n_rows: int
    columns: list[str]
    id_min: str
    id_max: str


@dataclass(frozen=True)
class IngestionManifest:
    run_id: int
    source: str
    endpoint: str
    status: str
    errors: list[str]
    params: dict[str, str]
    started_at_utc: datetime
    finished_at_utc: datetime
    result: IngestionResult


@dataclass(frozen=True)
class IngestionRun:
    run_id: int
    source: str
    endpoint: str
    status: str
    errors: list[str]
    params: dict[str, str]
    started_at_utc: datetime
    file_path: str | None
    sha256: str | None
    n_rows: int

    @classmethod
    def from_ingestion_manifest(cls, ingestion_manifest: IngestionManifest) -> Self:
        return cls(
            run_id=ingestion_manifest.run_id,
            source=ingestion_manifest.source,
            endpoint=ingestion_manifest.endpoint,
            status=ingestion_manifest.status,
            errors=ingestion_manifest.errors,
            params=ingestion_manifest.params,
            started_at_utc=ingestion_manifest.started_at_utc,
            file_path=ingestion_manifest.result.file_path,
            sha256=ingestion_manifest.result.sha256,
            n_rows=ingestion_manifest.result.n_rows,
        )


@dataclass
class GameIndex:
    game_id: str
    first_seen_run_id: int
    file_path: str


@dataclass
class RawRunPaths:
    data: Path | None
    manifest: Path
