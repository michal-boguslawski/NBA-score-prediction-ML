from nba_prediction.data.transforms.train_test_split import build_train_test_split
from nba_prediction.domain.pipeline import TableSource, TableSpec

PROCESSED_TABLES = {
    "train_test_split": TableSpec(
        name="train_test_split",
        sources={
            "team_games": TableSource("interim", "team_games"),
        },
        transform=build_train_test_split,
        layer="processed",
        params={
            "first_train_season": 1985,
            "first_val_season": 2020,
            "first_test_season": 2023,
        },
    )
}

PROCESSED_SCHEMA_VERSION = "v1"
