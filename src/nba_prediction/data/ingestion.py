from datetime import UTC, datetime
from typing import Literal

from nba_prediction.data.bronze import IngestionCatalog, RawFileStore, build_ingestion_manifest
from nba_prediction.data.sources.base import DataSource
from nba_prediction.data.sources.nba_stats import NBAStatsSource


class IngestionService:
    def __init__(
        self, source: DataSource, storage: RawFileStore, ingestion_catalog: IngestionCatalog
    ):
        self.source = source
        self.storage = storage
        self.ingestion_catalog = ingestion_catalog

    def ingest_season(
        self,
        season: str,
        season_type: str,
        endpoint: Literal["league_game_log"] = "league_game_log",
    ):
        started_at_utc = datetime.now(UTC)
        run_id = self.ingestion_catalog.next_run_id()
        game_ids = self.source.fetch_schedule(season, season_type)
        new_game_ids = self.ingestion_catalog.find_new_game_ids(game_ids)

        game_stats = self.source.fetch_stats(season, season_type, new_game_ids, endpoint)
        paths = self.storage.write(game_stats, endpoint, run_id, started_at_utc)

        self.ingestion_catalog.append_game_index(run_id, new_game_ids, paths.manifest)

        ingestion_manifest = build_ingestion_manifest(
            run_id,
            self.storage.source_name,
            endpoint,
            {"season": season, "season_type": season_type},
            started_at_utc,
            paths,
            game_stats,
        )
        self.ingestion_catalog.append_run(ingestion_manifest)

    def ingest_teams(self, endpoint: Literal["teams"] = "teams"):
        started_at_utc = datetime.now(UTC)
        run_id = self.ingestion_catalog.next_run_id()
        teams = self.source.fetch_teams()
        paths = self.storage.write(teams, endpoint, run_id, started_at_utc)

        ingestion_manifest = build_ingestion_manifest(
            run_id,
            self.storage.source_name,
            endpoint,
            {},
            started_at_utc,
            paths,
            teams,
            id_column="id",
        )
        self.ingestion_catalog.append_run(ingestion_manifest)


if __name__ == "__main__":
    source = NBAStatsSource()
    storage = RawFileStore(source.source_name)
    catalog = IngestionCatalog(source.source_name)
    ingestion_service = IngestionService(source, storage, catalog)
    # ingestion_service.ingest_season("2026-27", SeasonTypeAllStar.regular)
    ingestion_service.ingest_teams()
