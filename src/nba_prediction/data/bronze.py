import json
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pandera.pandas as pa

from nba_prediction.data.paths import RAW_PATH
from nba_prediction.domain.ingestion import (
    GameIndex,
    IngestionManifest,
    IngestionResult,
    IngestionRun,
    RawRunPaths,
)
from nba_prediction.utils import append_to_parquet, calculate_sha256, schema_from_dataclass

PAD_DIGITS = 4


class DatetimeEncoder(json.JSONEncoder):
    def default(self, o) -> str | Any:
        if isinstance(o, (date, datetime)):
            return o.isoformat()
        return super().default(o)


class RawFileStore:
    def __init__(self, source_name: str, raw_path=RAW_PATH):
        self.raw_path = raw_path
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.source_name = source_name

    def _file_base(self, run_id: int, endpoint: str, dt: datetime) -> Path:
        return (
            self.raw_path
            / self.source_name
            / endpoint
            / f"{dt.strftime('%Y-%m-%d')}"
            / f"run_{str(run_id).rjust(PAD_DIGITS, '0')}"
        )

    def write(
        self, data: pd.DataFrame, endpoint: str, run_id: int, started_at_utc: datetime
    ) -> RawRunPaths:
        file_base = self._file_base(run_id, endpoint, started_at_utc)
        file_base.parent.mkdir(parents=True, exist_ok=True)
        paths = RawRunPaths(
            data=file_base.with_suffix(".json.gz") if len(data) else None,
            manifest=file_base.with_suffix(".meta.json"),
        )

        if paths.data:
            data.to_json(paths.data, orient="records", lines=True, compression="gzip")
        return paths

    def read(self, file_path: Path, params: dict[str, str] | None = None) -> pd.DataFrame:
        df = pd.read_json(file_path, orient="records", lines=True, compression="gzip")
        if params:
            for param, value in params.items():
                df[param] = value
        return pa.typing.DataFrame(df)


class IngestionCatalog:
    def __init__(self, source_name: str, raw_path=RAW_PATH):
        self.raw_path = raw_path
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.source_name = source_name

    @property
    def _metadata_folder(self) -> Path:
        return self.raw_path / self.source_name / "_metadata"

    @property
    def game_index_path(self) -> Path:
        return self._metadata_folder / "game_index.parquet"

    @property
    def ingestion_runs_path(self) -> Path:
        return self._metadata_folder / "ingestion_runs.parquet"

    def next_run_id(self) -> int:
        if self.ingestion_runs_path.exists():
            df = pd.read_parquet(self.ingestion_runs_path)
            return int(df["run_id"].max()) + 1
        return 1

    def find_new_game_ids(self, game_ids: pd.Series) -> pd.Series:
        if self.game_index_path.exists():
            df = pd.read_parquet(self.game_index_path)
            return game_ids[~game_ids.isin(df["game_id"])]
        return game_ids

    def append_run(self, manifest: IngestionManifest) -> None:
        ingestion_run = IngestionRun.from_ingestion_manifest(manifest)
        append_to_parquet(
            self.ingestion_runs_path, asdict(ingestion_run), schema_from_dataclass(IngestionRun)
        )

    def append_game_index(self, run_id: int, game_ids: pd.Series, file_path: Path) -> None:
        if len(game_ids) == 0:
            return
        game_indices = [
            {"game_id": game_id, "first_seen_run_id": run_id, "file_path": str(file_path)}
            for game_id in game_ids
        ]
        append_to_parquet(self.game_index_path, game_indices, schema_from_dataclass(GameIndex))

    def find_runs(self, endpoint: str, filter_params: dict[str, str] | None = None) -> pd.DataFrame:
        if not self.ingestion_runs_path.exists():
            raise FileNotFoundError(f"No ingestion runs at {self.ingestion_runs_path}.")
        ingestion_runs = pd.read_parquet(self.ingestion_runs_path)
        ingestion_runs = ingestion_runs[
            (ingestion_runs["endpoint"] == endpoint) & (ingestion_runs["n_rows"] > 0)
        ]
        ingestion_runs["params"] = ingestion_runs["params"].map(dict)
        if len(ingestion_runs) == 0:
            raise FileNotFoundError(f"No data files found for endpoint '{endpoint}'.")

        if filter_params:
            mask = ingestion_runs["params"].apply(
                lambda params: all(params.get(p) == v for p, v in filter_params.items())
            )
            ingestion_runs = ingestion_runs.loc[mask]
        return ingestion_runs


def build_ingestion_manifest(
    run_id: int,
    source: str,
    endpoint: str,
    params: dict[str, str],
    started_at_utc: datetime,
    paths: RawRunPaths,
    data: pd.DataFrame,
    clock: datetime | None = None,
    id_column: str = "GAME_ID",
) -> IngestionManifest:
    ingestion_result = IngestionResult(
        file_path=str(paths.data) if paths.data else None,
        file_size=paths.data.stat().st_size / (1024**2)
        if paths.data is not None and paths.data.exists()
        else None,
        sha256=calculate_sha256(paths.data),
        n_rows=len(data),
        columns=data.columns.to_list(),
        id_min=str(data[id_column].min()),
        id_max=str(data[id_column].max()),
    )

    manifest_data = IngestionManifest(
        run_id=run_id,
        source=source,
        endpoint=endpoint,
        status="success",
        errors=[],
        params=params,
        started_at_utc=started_at_utc,
        finished_at_utc=(clock or datetime.now(UTC)),
        result=ingestion_result,
    )
    with paths.manifest.open("w", encoding="utf-8") as f:
        json.dump(
            asdict(manifest_data),
            f,
            indent=2,
            cls=DatetimeEncoder,
        )
    return manifest_data
