import pandas as pd
import pandera.pandas as pa

from nba_prediction.domain.pipeline import ValidationResult
from nba_prediction.domain.tables.features import create_season_averages_schema
from nba_prediction.domain.tables.games import TeamGames
from nba_prediction.utils import validate_and_quarantine


@pa.check_types
def build_season_averages(
    team_games: pa.typing.DataFrame[TeamGames],
    variables: list[str],
    group_keys: list[str] | None = None,
) -> ValidationResult:
    df = team_games.copy()
    group_keys = group_keys or []

    df = df.sort_values("game_date")

    groups = df.groupby(["team_id", "season", *group_keys])

    means = {
        f"{variable.lower()}_season_mean": groups[variable].transform(
            lambda x: x.expanding().mean().shift(1)
        )
        for variable in variables
    }

    stds = {
        f"{variable.lower()}_season_std": groups[variable].transform(
            lambda x: x.expanding().std().shift(1)
        )
        for variable in variables
    }
    result = pd.DataFrame(
        {
            "game_id": df["game_id"],
            "team_id": df["team_id"],
            # **{key: df[key] for key in group_keys},
            **means,
            **stds,
        },
        index=df.index,
    )
    schema = create_season_averages_schema(
        variables,
    )

    return validate_and_quarantine(result, schema)
