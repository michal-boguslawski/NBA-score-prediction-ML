from nba_prediction.data.transforms.games import build_team_games
from nba_prediction.domain.pipeline import TableSource, TableSpec

INTERIM_TABLES = {
    "team_games": TableSpec(
        name="team_games",
        sources={"raw": TableSource("raw", "league_game_log")},
        transform=build_team_games,
        layer="interim",
    ),
}

INTERIM_SCHEMA_VERSION = "v1"
