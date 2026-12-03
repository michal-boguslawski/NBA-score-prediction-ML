import pandera.pandas as pa


class TeamGames(pa.DataFrameModel):
    game_id: str
    team_id: str
    opponent_id: str
    is_home: bool
    game_date: str
    season: str
    season_type: str

    @pa.dataframe_check
    @classmethod
    def opponent_differs(cls, df):
        return df["team_id"] != df["opponent_id"]

    class Config(pa.DataFrameModel.Config):
        strict = True  # no unexpected columns
        coerce = True
        unique = ["game_id", "team_id"]
