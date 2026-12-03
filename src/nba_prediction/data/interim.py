from nba_prediction.data.transforms.games import build_team_games
from nba_prediction.data.transforms.rolling_mean import build_rolling_mean
from nba_prediction.domain.pipeline import TableSource, TableSpec

INTERIM_TABLES = {
    "team_games": TableSpec(
        name="team_games",
        sources={"raw": TableSource("raw", "league_game_log")},
        transform=build_team_games,
        layer="interim",
    ),
    "rolling_means": TableSpec(
        name="rolling_means",
        sources={
            "raw": TableSource("raw", "league_game_log"),
            "team_games": TableSource("interim", "team_games"),
        },
        transform=build_rolling_mean,
        layer="interim",
        params={
            "variables": [
                "MIN",
                "FGM",
                "FGA",
                "FG3M",
                "FG3A",
                "FTM",
                "FTA",
                "OREB",
                "DREB",
                "REB",
                "AST",
                "STL",
                "BLK",
                "TOV",
                "PTS",
            ],
            "periods": [5, 10, 20],
        },
    ),
}

INTERIM_SCHEMA_VERSION = "v1"
