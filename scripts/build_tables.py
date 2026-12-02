from nba_prediction.data.interim import INTERIM_SCHEMA_VERSION, INTERIM_TABLES
from nba_prediction.data.pipeline import Layers, build_table
from nba_prediction.data.processed import PROCESSED_SCHEMA_VERSION, PROCESSED_TABLES
from nba_prediction.data.storage import INTERIM_PATH, PROCESSED_PATH, BronzeStorage, TableStorage


def main(table_names: list[str]):
    layers = Layers(
        bronze=BronzeStorage("nba_api"),
        silver=TableStorage(INTERIM_PATH, INTERIM_SCHEMA_VERSION),
        gold=TableStorage(PROCESSED_PATH, PROCESSED_SCHEMA_VERSION),
    )
    all_tables = {**INTERIM_TABLES, **PROCESSED_TABLES}
    for name in table_names or all_tables:
        build_table(all_tables[name], layers)


if __name__ == "__main__":
    main(["team_games"])
