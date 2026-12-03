from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pandera.pandas as pa

from nba_prediction.data.bronze import IngestionCatalog, RawFileStore
from nba_prediction.data.interim import INTERIM_SCHEMA_VERSION
from nba_prediction.data.paths import INTERIM_PATH, PROCESSED_PATH
from nba_prediction.data.processed import PROCESSED_SCHEMA_VERSION
from nba_prediction.data.table import TableCatalog, TableStore, build_record
from nba_prediction.domain.builds import BuildInfo
from nba_prediction.domain.pipeline import TableSource, TableSpec


@dataclass
class Layers:
    bronze: RawFileStore
    bronze_catalog: IngestionCatalog
    silver: TableStore
    silver_catalog: TableCatalog
    gold: TableStore
    gold_catalog: TableCatalog

    @property
    def stores(self) -> dict[str, TableStore]:
        return {"interim": self.silver, "processed": self.gold}

    @property
    def catalogs(self) -> dict[str, TableCatalog]:
        return {"interim": self.silver_catalog, "processed": self.gold_catalog}

    def load(self, src: TableSource) -> pa.typing.DataFrame | None:
        match src.layer:
            case "raw":
                runs = self.bronze_catalog.find_runs(src.name, src.filters)
                if len(runs) == 0:
                    return
                dfs = [
                    self.bronze.read(row["file_path"], row["params"]) for _, row in runs.iterrows()
                ]
                return pd.concat(dfs, ignore_index=True)
            case "interim":
                storage = TableStore(INTERIM_PATH, src.schema_version or INTERIM_SCHEMA_VERSION)
                return storage.load(src.name)
            case "processed":
                storage = TableStore(PROCESSED_PATH, src.schema_version or PROCESSED_SCHEMA_VERSION)
                return storage.load(src.name)

    def save(
        self,
        layer: str,
        name: str,
        df: pd.DataFrame,
        info: BuildInfo,
        started_at_utc: datetime,
    ) -> Path:

        store = self.stores[layer]
        file_path = store.save(name, df, info)

        record = build_record(name, store.schema_version, info, started_at_utc, file_path, df)
        catalog = self.catalogs[layer]
        catalog.append(record)
        catalog.register_features(name, df, ("game_id", "team_id"), info.version_id)

        return file_path


def build_table(spec: TableSpec, layers: Layers) -> Path:
    started_at_utc = datetime.now(UTC)
    inputs = {key: layers.load(src) for key, src in spec.sources.items()}
    out = spec.transform(**inputs, **(spec.params or {}))
    info = BuildInfo(
        version_id=INTERIM_SCHEMA_VERSION,
        input_refs=[value.name for value in spec.sources.values()],
        transform=f"{spec.transform.__module__}.{spec.transform.__name__}",
    )
    return layers.save(spec.layer, spec.name, out, info, started_at_utc)
