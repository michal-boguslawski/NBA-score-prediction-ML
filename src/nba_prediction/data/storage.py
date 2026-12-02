import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import pandera.pandas as pa

from nba_prediction.data.interim import INTERIM_SCHEMA_VERSION
from nba_prediction.data.processed import PROCESSED_SCHEMA_VERSION
from nba_prediction.domain.builds import BuildInfo, BuildRecord
from nba_prediction.domain.ingestion import (
    GameIndex,
    IngestionManifest,
    IngestionResult,
    IngestionRun,
)
from nba_prediction.utils import append_to_parquet, calculate_sha256, schema_from_dataclass

DATA_PATH = Path(__file__).parent.parent.parent.parent / "data"
RAW_PATH = DATA_PATH / "raw"
INTERIM_PATH = DATA_PATH / "interim"
PROCESSED_PATH = DATA_PATH / "processed"
PAD_DIGITS = 4


class BronzeStorage:
    def __init__(self, source_name: str, raw_path: Path = RAW_PATH):
        self.raw_path = raw_path
        self.raw_path.mkdir(parents=True, exist_ok=True)
        self.source_name = source_name

    @property
    def folder_path(self) -> Path:
        return self.raw_path / self.source_name

    @property
    def _metadata_folder(self) -> Path:
        return self.folder_path / "_metadata"

    def get_new_run_id(self) -> int:
        ingestion_runs = self._metadata_folder / "ingestion_runs.parquet"
        if ingestion_runs.exists():
            df = pd.read_parquet(ingestion_runs)
            return int(df["run_id"].max()) + 1
        return 1

    def find_new_game_ids(self, game_ids: pd.Series) -> pd.Series:
        ingestion_runs = self._metadata_folder / "game_index.parquet"

        if ingestion_runs.exists():
            df = pd.read_parquet(ingestion_runs)
            return game_ids[~game_ids.isin(df["game_id"])]

        return game_ids

    def save_raw(self, endpoint: str, data: pd.DataFrame, params: dict[str, Any]) -> Path | None:
        status = "Started"
        file_path = None
        started_at_utc = datetime.now(UTC)
        run_id = self.get_new_run_id()
        file_base = (
            self.folder_path
            / endpoint
            / started_at_utc.strftime("%Y-%m-%d")
            / f"run_{str(run_id).rjust(PAD_DIGITS, '0')}"
        )
        file_base.parent.mkdir(parents=True, exist_ok=True)

        if len(data) > 0:
            file_path = file_base.with_suffix(".json.gz")
            data.to_json(file_path, orient="records", compression="gzip", indent=2)
        status = "Finished"

        # Save manifest
        self.save_metadata(
            file_base, status, run_id, endpoint, params, started_at_utc, file_path, data
        )
        return file_path

    def save_metadata(
        self,
        file_base: Path,
        status: str,
        run_id: int,
        endpoint: str,
        params: dict[str, Any],
        started_at_utc: datetime,
        file_path: Path | None,
        data: pd.DataFrame,
    ):
        manifest_path = file_base.with_suffix(".meta.json")

        manifest_data = IngestionManifest(
            run_id=run_id,
            source=self.source_name,
            endpoint=endpoint,
            status=status,
            errors=[],
            params=params,
            started_at_utc=started_at_utc.isoformat(),
            finished_at_utc=datetime.now(UTC).isoformat(),
            result=IngestionResult(
                file_path=str(file_path) if file_path else None,
                file_size=file_path.stat().st_size / (1024**2)
                if file_path is not None and file_path.exists()
                else None,
                sha256=calculate_sha256(file_path),
                n_rows=len(data),
                columns=data.columns.to_list(),
                game_id_min=str(data["GAME_ID"].min()),
                game_id_max=str(data["GAME_ID"].max()),
            ),
        )

        with manifest_path.open("w", encoding="utf-8") as f:
            json.dump(asdict(manifest_data), f, indent=2)

        self._metadata_folder.mkdir(parents=True, exist_ok=True)
        runs_catalog_path = self._metadata_folder / "ingestion_runs.parquet"
        ingestion_run = IngestionRun.from_ingestion_manifest(manifest_data)
        append_to_parquet(
            runs_catalog_path, asdict(ingestion_run), schema_from_dataclass(IngestionRun)
        )

        game_index_path = self._metadata_folder / "game_index.parquet"
        game_indices = [
            {"game_id": game_id, "first_seen_run_id": run_id, "file_path": str(file_path)}
            for game_id in data["GAME_ID"].drop_duplicates()
        ]
        append_to_parquet(
            game_index_path,
            game_indices,
            schema_from_dataclass(GameIndex),
        )

    def load_raw(
        self, endpoint: str, filter_params: dict[str, str] | None = None
    ) -> pa.typing.DataFrame:
        ingestion_runs_path = self._metadata_folder / "ingestion_runs.parquet"
        if not ingestion_runs_path.exists():
            raise FileNotFoundError(f"No ingestion runs at {ingestion_runs_path}.")

        ingestion_runs = pd.read_parquet(ingestion_runs_path)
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

        dfs = []
        for _, row in ingestion_runs.iterrows():
            df = pd.read_json(row["file_path"], orient="records", compression="gzip")
            for param, value in row["params"].items():
                df[param] = value
            dfs.append(df)

        return pd.concat(dfs, ignore_index=True)


class TableStorage:
    def __init__(self, layer_root: Path, schema_version: str):
        self.layer_root = layer_root  # everything else derives from this
        self.schema_version = schema_version

    @property
    def data_path(self) -> Path:
        return self.layer_root / self.schema_version

    @property
    def metadata_path(self) -> Path:
        return self.layer_root / "_metadata"

    def path_for(self, table_name: str) -> Path:
        return self.data_path / f"{table_name}.parquet"

    def save(self, table_name: str, df: pa.typing.DataFrame, info: BuildInfo) -> Path:
        started_at_utc = datetime.now(UTC)
        file_path = self.path_for(table_name)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(file_path)

        build_record = BuildRecord(
            table_name,
            schema_version=self.schema_version,
            build=info,
            started_at_utc=started_at_utc.isoformat(),
            finished_at_utc=datetime.now(UTC).isoformat(),
            file_path=str(file_path),
            sha256=calculate_sha256(file_path),
            n_rows=len(df),
        )
        metadata_path = self.metadata_path / "builds.parquet"
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        append_to_parquet(metadata_path, asdict(build_record), schema_from_dataclass(BuildRecord))
        return file_path

    def load(self, table_name: str) -> pa.typing.DataFrame: ...


silver = TableStorage(INTERIM_PATH, INTERIM_SCHEMA_VERSION)
gold = TableStorage(PROCESSED_PATH, PROCESSED_SCHEMA_VERSION)  # future, zero new code
