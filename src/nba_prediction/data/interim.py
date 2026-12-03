from nba_prediction.data.transforms.games import build_team_games
from nba_prediction.data.transforms.rolling_mean import build_rolling_mean
from nba_prediction.data.transforms.season_averages import build_season_averages
from nba_prediction.data.transforms.teams import build_teams
from nba_prediction.domain.pipeline import TableSource, TableSpec

ALL_VARIABLES = [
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
]

INTERIM_TABLES = {
    "team_games": TableSpec(
        name="team_games",
        sources={"raw": TableSource("raw", "league_game_log")},
        transform=build_team_games,
        layer="interim",
        register_features=False,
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
            "variables": ALL_VARIABLES,
            "periods": [5, 10, 20],
        },
    ),
    "rolling_means_same_venue": TableSpec(
        name="rolling_means_same_venue",
        sources={
            "raw": TableSource("raw", "league_game_log"),
            "team_games": TableSource("interim", "team_games"),
        },
        transform=build_rolling_mean,
        layer="interim",
        params={"variables": ALL_VARIABLES, "periods": [5, 10, 20], "group_keys": ["is_home"]},
    ),
    "season_averages": TableSpec(
        name="season_averages",
        sources={
            "raw": TableSource("raw", "league_game_log"),
            "team_games": TableSource("interim", "team_games"),
        },
        transform=build_season_averages,
        layer="interim",
        params={
            "variables": ALL_VARIABLES,
        },
    ),
    "season_averages_same_venue": TableSpec(
        name="season_averages_same_venue",
        sources={
            "raw": TableSource("raw", "league_game_log"),
            "team_games": TableSource("interim", "team_games"),
        },
        transform=build_season_averages,
        layer="interim",
        params={"variables": ALL_VARIABLES, "group_keys": ["is_home"]},
    ),
    "teams": TableSpec(
        name="teams",
        sources={
            "raw_teams": TableSource("raw", "teams"),
        },
        transform=build_teams,
        layer="interim",
        register_features=False,
    ),
}

INTERIM_SCHEMA_VERSION = "v1"
