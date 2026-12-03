from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

from nba_prediction.domain.builds import BuildInfo, BuildRecord
from nba_prediction.domain.feature import Feature
from nba_prediction.utils import append_to_parquet, calculate_sha256, schema_from_dataclass


class TableCatalog:
    def __init__(self, layer_root: Path):
        self.layer_root = layer_root

    @property
    def _metadata_folder(self) -> Path:
        return self.layer_root / "_metadata"

    def _metadata_build_path(self) -> Path:
        return self._metadata_folder / "build_info.parquet"

    def _metadata_features_path(self) -> Path:
        return self._metadata_folder / "feature_catalog.parquet"

    def append(self, record: BuildRecord) -> None:
        metadata_path = self._metadata_build_path()
        append_to_parquet(metadata_path, asdict(record), schema_from_dataclass(BuildRecord))

    def register_features(
        self,
        table_name: str,
        df: pd.DataFrame,
        entity_keys: tuple[str, ...],
        version_id: str,
        clock: str | None = None,
    ) -> None:
        feature_columns = set(df.columns) - set(entity_keys)
        features = [
            {
                "feature_name": feature,
                "table_name": table_name,
                "entity_keys": entity_keys,
                "dtype": str(df[feature].dtype),
                "version_id": version_id,
                "created_at": clock or datetime.now(UTC),
            }
            for feature in feature_columns
        ]
        metadata_path = self._metadata_features_path()
        append_to_parquet(metadata_path, features, schema_from_dataclass(Feature))


class TableStore:
    def __init__(self, layer_root: Path, schema_version: str | None = None):
        self.layer_root = layer_root  # everything else derives from this
        self.schema_version = schema_version

    @property
    def data_path(self) -> Path:
        if self.schema_version:
            return self.layer_root / self.schema_version
        return self.layer_root

    def path_for(self, table_name: str) -> Path:
        return self.data_path / f"{table_name}.parquet"

    def save(self, table_name: str, df: pd.DataFrame, info: BuildInfo) -> Path:
        file_path = self.path_for(table_name)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(file_path)
        return file_path

    def load(self, table_name: str) -> pd.DataFrame:
        file_path = self.path_for(table_name)
        if not file_path.exists():
            raise FileNotFoundError(f"No data file found for table '{table_name}'.")
        return pa.typing.DataFrame(pd.read_parquet(file_path))


def build_record(
    table_name: str,
    schema_version: str | None,
    info: BuildInfo,
    started_at_utc: datetime,
    file_path: Path,
    df: pd.DataFrame,
    clock: datetime | None = None,
) -> BuildRecord:
    return BuildRecord(
        table_name=table_name,
        schema_version=schema_version,
        build=info,
        started_at_utc=started_at_utc,
        finished_at_utc=(clock or datetime.now(UTC)),
        file_path=str(file_path),
        sha256=calculate_sha256(file_path),
        n_rows=len(df),
    )
