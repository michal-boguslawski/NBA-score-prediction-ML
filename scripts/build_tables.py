from tqdm import tqdm

from nba_prediction.data.bronze import IngestionCatalog, RawFileStore
from nba_prediction.data.interim import INTERIM_SCHEMA_VERSION, INTERIM_TABLES
from nba_prediction.data.paths import INTERIM_PATH, PROCESSED_PATH, QUARANTINE_PATH
from nba_prediction.data.pipeline import Layers, build_table
from nba_prediction.data.processed import PROCESSED_SCHEMA_VERSION, PROCESSED_TABLES
from nba_prediction.data.table import TableCatalog, TableStore


def main(table_names: list[str], source_name: str = "nba_api"):
    bronze_store = RawFileStore(source_name)
    bronze_catalog = IngestionCatalog(source_name)
    layers = Layers(
        bronze=bronze_store,
        bronze_catalog=bronze_catalog,
        silver=TableStore(INTERIM_PATH, INTERIM_SCHEMA_VERSION),
        silver_catalog=TableCatalog(INTERIM_PATH),
        gold=TableStore(PROCESSED_PATH, PROCESSED_SCHEMA_VERSION),
        gold_catalog=TableCatalog(PROCESSED_PATH),
        quarantine_storage=TableStore(QUARANTINE_PATH),
    )
    all_tables = {**INTERIM_TABLES, **PROCESSED_TABLES}
    selected_tables = table_names or list(all_tables)

    with tqdm(total=len(selected_tables), desc="Building tables", unit="table") as pbar:
        for name in selected_tables:
            pbar.set_description(f"Building {name}")
            build_table(all_tables[name], layers)
            pbar.update(1)


if __name__ == "__main__":
    main(
        [
            "teams",
            "team_games",
            "rolling_means",
            "rolling_means_same_venue",
            "season_averages",
            "season_averages_same_venue",
        ]
    )
