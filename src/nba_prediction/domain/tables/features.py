import pandera.pandas as pa

from nba_prediction.domain.tables.schemas import create_feature_schema


def create_rolling_mean_schema(
    variables: list[str],
    periods: list[int],
) -> pa.DataFrameSchema:
    features = []
    features.extend(
        [f"{variable.lower()}_mean_{period}" for period in periods for variable in variables]
    )
    features.extend(
        [f"{variable.lower()}_std_{period}" for period in periods for variable in variables]
    )
    return create_feature_schema(features)


def create_season_averages_schema(
    variables: list[str],
) -> pa.DataFrameSchema:
    features = []
    features.extend([f"{variable.lower()}_season_mean" for variable in variables])
    features.extend([f"{variable.lower()}_season_std" for variable in variables])
    return create_feature_schema(features)
