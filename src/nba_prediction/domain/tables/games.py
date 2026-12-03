from datetime import datetime

import pandas as pd
import pandera.pandas as pa


class TeamGames(pa.DataFrameModel):
    game_id: int = pa.Field(nullable=False, coerce=True)
    team_id: int = pa.Field(nullable=False, coerce=True)
    opponent_id: int = pa.Field(nullable=False, coerce=True)
    is_home: bool = pa.Field(nullable=False, coerce=True)
    game_date: datetime = pa.Field(nullable=False, coerce=True)
    season: str = pa.Field(nullable=False, coerce=True)
    season_type: str = pa.Field(nullable=False, coerce=True)

    @pa.dataframe_check
    @classmethod
    def opponent_differs(cls, df: pa.typing.DataFrame) -> pd.Series:
        return df["team_id"] != df["opponent_id"]

    class Config(pa.DataFrameModel.Config):
        strict = True  # no unexpected columns
        coerce = True
        unique = ["game_id", "team_id"]
