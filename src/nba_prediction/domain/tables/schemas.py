import pandera.pandas as pa


def create_feature_schema(
    feature_columns: list[str],
) -> pa.DataFrameSchema:

    columns = {
        "game_id": pa.Column(int),
        "team_id": pa.Column(int),
    }

    columns.update({column: pa.Column(float, nullable=True) for column in feature_columns})

    return pa.DataFrameSchema(
        columns=columns,
        strict=True,
    )
