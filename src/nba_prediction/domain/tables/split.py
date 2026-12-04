from datetime import datetime

import pandera.pandas as pa


class TrainTestSplit(pa.DataFrameModel):
    game_id: int = pa.Field(nullable=False, coerce=True)
    season: str = pa.Field(nullable=False, coerce=True)
    season_type: str = pa.Field(nullable=False, coerce=True)
    game_date: datetime = pa.Field(nullable=False, coerce=True)
    split: str = pa.Field(nullable=False, coerce=True, isin=["train", "val", "test"])

    class Config(pa.DataFrameModel.Config):
        strict = True  # no unexpected columns
        coerce = True
        unique = ["game_id"]
