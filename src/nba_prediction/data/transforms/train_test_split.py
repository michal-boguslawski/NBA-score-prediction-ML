from datetime import UTC, datetime

import pandera.pandas as pa

from nba_prediction.domain.pipeline import ValidationResult
from nba_prediction.domain.tables.games import TeamGames
from nba_prediction.domain.tables.split import TrainTestSplit
from nba_prediction.utils import validate_and_quarantine


@pa.check_types
def build_train_test_split(
    team_games: pa.typing.DataFrame[TeamGames],
    first_train_season: int,
    first_val_season: int,
    first_test_season: int,
) -> ValidationResult:
    current_year = datetime.now(UTC).year
    split_by_season = {
        **{
            f"{year}-{(year + 1) % 100:02d}": "train"
            for year in range(first_train_season, first_val_season)
        },
        **{
            f"{year}-{(year + 1) % 100:02d}": "val"
            for year in range(first_val_season, first_test_season)
        },
        **{
            f"{year}-{(year + 1) % 100:02d}": "test"
            for year in range(first_test_season, current_year + 1)
        },
    }

    games = (
        team_games[["game_id", "season", "season_type", "game_date"]]
        .drop_duplicates("game_id")
        .copy()
    )
    games["split"] = games["season"].map(split_by_season)
    games = games[~games["split"].isna()]
    games = games.reset_index(drop=True)

    return validate_and_quarantine(games, TrainTestSplit.to_schema())
