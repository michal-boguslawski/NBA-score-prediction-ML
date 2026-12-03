from datetime import datetime

import pandas as pd
import pandera.pandas as pa

INTEGER_COLUMNS = [
    "fgm",
    "fga",
    "fg3m",
    "fg3a",
    "ftm",
    "fta",
    "oreb",
    "dreb",
    "reb",
    "ast",
    "stl",
    "blk",
    "tov",
    "pf",
    "pts",
]


class TeamGames(pa.DataFrameModel):
    game_id: int = pa.Field(nullable=False, coerce=True)
    team_id: int = pa.Field(nullable=False, coerce=True)
    opponent_id: int = pa.Field(nullable=False, coerce=True)
    is_home: bool = pa.Field(nullable=False, coerce=True)
    game_date: datetime = pa.Field(nullable=False, coerce=True)
    season: str = pa.Field(nullable=False, coerce=True)
    season_type: str = pa.Field(nullable=False, coerce=True)
    wl: str = pa.Field(nullable=True, isin=["W", "L"], coerce=True)
    min: int = pa.Field(nullable=False, coerce=True, gt=0)
    fgm: int = pa.Field(nullable=False, coerce=True, ge=0)
    fga: int = pa.Field(nullable=True, coerce=True, ge=0)
    fg3m: int = pa.Field(nullable=False, coerce=True, ge=0)
    fg3a: int = pa.Field(nullable=True, coerce=True, ge=0)
    ftm: int = pa.Field(nullable=False, coerce=True, ge=0)
    fta: int = pa.Field(nullable=False, coerce=True, ge=0)
    oreb: int = pa.Field(nullable=True, coerce=True, ge=0)
    dreb: int = pa.Field(nullable=True, coerce=True, ge=0)
    reb: int = pa.Field(nullable=True, coerce=True, ge=0)
    ast: int = pa.Field(nullable=True, coerce=True, ge=0)
    stl: int = pa.Field(nullable=True, coerce=True, ge=0)
    blk: int = pa.Field(nullable=True, coerce=True, ge=0)
    tov: int = pa.Field(nullable=True, coerce=True, ge=0)
    pf: int = pa.Field(nullable=True, coerce=True, ge=0)
    pts: int = pa.Field(nullable=False, coerce=True, gt=0)
    plus_minus: int = pa.Field(nullable=False, coerce=True)

    @pa.dataframe_parser
    def parse_integer_columns(cls, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        for col in INTEGER_COLUMNS:
            df[col] = pd.to_numeric(df[col], errors="raise")

        return df

    @pa.parser("wl", source=["wl", "plus_minus"])
    def fill_missing_wl(cls, df: pd.DataFrame) -> pd.DataFrame:
        wl = df["wl"].mask(df["wl"].str.strip().eq(""))

        derived = pd.Series(
            pd.NA,
            index=df.index,
            dtype="string",
        )
        derived.loc[df["plus_minus"] > 0] = "W"
        derived.loc[df["plus_minus"] < 0] = "L"

        return pd.DataFrame({"wl": wl.fillna(derived)})

    @pa.dataframe_check
    @classmethod
    def opponent_differs(cls, df: pa.typing.DataFrame) -> pd.Series:
        return df["team_id"] != df["opponent_id"]

    # @pa.dataframe_check
    # @classmethod
    # def points_match(cls, df: pa.typing.DataFrame) -> pd.Series:
    #     return df["pts"] == (df["fgm"] * 2 + df["fg3m"] * 3 + df["ftm"])

    class Config(pa.DataFrameModel.Config):
        strict = True  # no unexpected columns
        coerce = True
        unique = ["game_id", "team_id"]
