from tqdm import tqdm

from nba_prediction.data.bronze import IngestionCatalog, RawFileStore
from nba_prediction.data.ingestion import IngestionService
from nba_prediction.data.sources.nba_stats import NBAStatsSource


def main(seasons: list[int], season_types: list[str]):
    source = NBAStatsSource()
    storage = RawFileStore(source.source_name)
    catalog = IngestionCatalog(source.source_name)
    ingestion_service = IngestionService(source, storage, catalog)

    total = len(seasons) * len(season_types) + 1

    with tqdm(total=total, desc="NBA ingestion", unit="task") as pbar:
        for season in seasons:
            season_str = f"{season}-{str(season + 1)[-2:]}"
            for season_type in season_types:
                pbar.set_description(f"Ingesting {season_str} ({season_type})")
                ingestion_service.ingest_season(season_str, season_type)
                pbar.update(1)

        pbar.set_description("Ingesting teams")
        ingestion_service.ingest_teams()
        pbar.update(1)


if __name__ == "__main__":
    seasons = [i for i in range(1980, 2027)]
    season_types = ["Regular Season", "Playoffs"]
    main(seasons, season_types)
