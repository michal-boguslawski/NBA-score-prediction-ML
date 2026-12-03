from nba_prediction.data.bronze import IngestionCatalog, RawFileStore
from nba_prediction.data.ingestion import IngestionService
from nba_prediction.data.sources.nba_stats import NBAStatsSource


def main(seasons: list[int], season_types: list[str]):
    source = NBAStatsSource()
    storage = RawFileStore(source.source_name)
    catalog = IngestionCatalog(source.source_name)
    ingestion_service = IngestionService(source, storage, catalog)

    for season in seasons:
        season_str = f"{season}-{str(season + 1)[-2:]}"
        for season_type in season_types:
            ingestion_service.ingest_season(season_str, season_type)


if __name__ == "__main__":
    seasons = [i for i in range(1980, 2027)]
    season_types = ["Regular Season", "Playoffs"]
    main(seasons, season_types)
