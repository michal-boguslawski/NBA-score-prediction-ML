from dataclasses import dataclass
from pathlib import Path

import pandera.pandas as pa

from nba_prediction.data.interim import INTERIM_SCHEMA_VERSION
from nba_prediction.data.processed import PROCESSED_SCHEMA_VERSION
from nba_prediction.data.storage import INTERIM_PATH, PROCESSED_PATH, BronzeStorage, TableStorage
from nba_prediction.domain.builds import BuildInfo
from nba_prediction.domain.pipeline import TableSource, TableSpec


@dataclass
class Layers:
    bronze: BronzeStorage
    silver: TableStorage
    gold: TableStorage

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
                storage = TableStorage(INTERIM_PATH, src.schema_version or INTERIM_SCHEMA_VERSION)
                return storage.load(src.name)
            case "processed":
                storage = TableStorage(
                    PROCESSED_PATH, src.schema_version or PROCESSED_SCHEMA_VERSION
                )
                return storage.load(src.name)

    def save(self, layer: str, name: str, df: pa.typing.DataFrame, info: BuildInfo) -> Path:
        return {"interim": self.silver, "processed": self.gold}[layer].save(name, df, info)


def build_table(spec: TableSpec, layers: Layers) -> Path:
    inputs = {key: layers.load(src) for key, src in spec.sources.items()}
    out = spec.transform(**inputs)
    info = BuildInfo(
        version_id=INTERIM_SCHEMA_VERSION,
        input_refs=[value.name for value in spec.sources.values()],
        transform=f"{spec.transform.__module__}.{spec.transform.__name__}",
    )
    return layers.save(spec.layer, spec.name, out, info)
