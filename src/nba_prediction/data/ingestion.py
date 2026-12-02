from typing import Literal

from nba_api.stats.library.parameters import SeasonTypeAllStar

from nba_prediction.data.sources.base import DataSource
from nba_prediction.data.sources.nba_stats import NBAStatsSource
from nba_prediction.data.storage import BronzeStorage


class IngestionService:
    def __init__(self, source: DataSource, storage: BronzeStorage):
        self.source = source
        self.storage = storage

    def ingest_season(
        self,
        season: str,
        season_type: str,
        endpoint: Literal["league_game_log"] = "league_game_log",
    ):
        game_ids = self.source.fetch_schedule(season, season_type)
        new_game_ids = self.storage.find_new_game_ids(game_ids)
        game_stats = self.source.fetch_stats(season, season_type, new_game_ids, endpoint)
        self.storage.save_raw(
            endpoint, game_stats, params={"season": season, "season_type": season_type}
        )


if __name__ == "__main__":
    source = NBAStatsSource()
    storage = BronzeStorage(source.source_name)
    ingestion_service = IngestionService(source, storage)
    ingestion_service.ingest_season("2026-27", SeasonTypeAllStar.regular)
