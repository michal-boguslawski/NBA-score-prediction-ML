# from nba_prediction.data.transforms.rolling_mean import build_rolling_mean
# from nba_prediction.domain.pipeline import TableSource, TableSpec

PROCESSED_TABLES = {
    # "pts_rolling_mean": TableSpec(
    #     name="pts_rolling_mean",
    #     sources={
    #         "raw": TableSource("raw", "league_game_log"),
    #         "team_games": TableSource("interim", "team_games"),
    #     },
    #     transform=build_rolling_mean,
    #     layer="processed",
    #     params={"target_variable": "PTS", "periods": [5, 10, 20]},
    # )
}

PROCESSED_SCHEMA_VERSION = "v1"
