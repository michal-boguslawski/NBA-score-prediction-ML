# from nba_prediction.data.pipeline import TableSource, TableSpec

PROCESSED_TABLES = {
    # "team_form": TableSpec(
    #     name="team_form",
    #     sources={"team_games": TableSource("interim", "team_games")},
    #     transform=build_team_form,
    #     layer="processed",
    # ),
    # mixed inputs work too — e.g. features joining an interim table
    # with a *different* raw endpoint, no special casing:
    # sources={"games": TableSource("interim", "team_games"),
    #          "box": TableSource("raw", "TeamGameLogs")},
}

PROCESSED_SCHEMA_VERSION = "v1"
