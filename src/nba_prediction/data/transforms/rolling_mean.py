import pandas as pd
import pandera.pandas as pa

from nba_prediction.domain.pipeline import ValidationResult
from nba_prediction.domain.tables.features import create_rolling_mean_schema
from nba_prediction.domain.tables.games import TeamGames
from nba_prediction.utils import validate_and_quarantine


@pa.check_types
def build_rolling_mean(
    team_games: pa.typing.DataFrame[TeamGames],
    variables: list[str],
    periods: list[int],
    group_keys: list[str] | None = None,
) -> ValidationResult:
    df = team_games.copy()
    group_keys = group_keys or []

    df = df.sort_values("game_date")

    groups = df.groupby(["team_id", *group_keys])

    if len(periods) == 0:
        raise ValueError("Missing periods")

    means = {
        f"{variable.lower()}_mean_{period}": groups[variable].transform(
            lambda x, window=period: x.shift(1).rolling(window=window, min_periods=1).mean()
        )
        for period in periods
        for variable in variables
    }

    stds = {
        f"{variable.lower()}_std_{period}": groups[variable].transform(
            lambda x, window=period: x.shift(1).rolling(window=window, min_periods=2).std()
        )
        for period in periods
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
    schema = create_rolling_mean_schema(
        variables,
        periods,
    )

    return validate_and_quarantine(result, schema)
