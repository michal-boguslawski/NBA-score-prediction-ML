import pandera.pandas as pa


class RawLeagueGameLog(pa.DataFrameModel):
    """Preconditions: exactly the columns build_team_games consumes."""

    SEASON_ID: str = pa.Field(nullable=False, coerce=True)
    TEAM_ID: str = pa.Field(nullable=False, coerce=True)
    TEAM_ABBREVIATION: str = pa.Field(nullable=True, coerce=True)
    TEAM_NAME: str = pa.Field(nullable=True, coerce=True)
    GAME_ID: str = pa.Field(nullable=False, coerce=True)
    GAME_DATE: str = pa.Field(nullable=False, coerce=True)
    MATCHUP: str = pa.Field(nullable=True, coerce=True)
    WL: str = pa.Field(nullable=True, coerce=True)
    MIN: str = pa.Field(nullable=True, coerce=True)
    FGM: str = pa.Field(nullable=True, coerce=True)
    FGA: str = pa.Field(nullable=True, coerce=True)
    FG_PCT: str = pa.Field(nullable=True, coerce=True)
    FG3M: str = pa.Field(nullable=True, coerce=True)
    FG3A: str = pa.Field(nullable=True, coerce=True)
    FG3_PCT: str = pa.Field(nullable=True, coerce=True)
    FTM: str = pa.Field(nullable=True, coerce=True)
    FTA: str = pa.Field(nullable=True, coerce=True)
    FT_PCT: str = pa.Field(nullable=True, coerce=True)
    OREB: str = pa.Field(nullable=True, coerce=True)
    DREB: str = pa.Field(nullable=True, coerce=True)
    REB: str = pa.Field(nullable=True, coerce=True)
    AST: str = pa.Field(nullable=True, coerce=True)
    STL: str = pa.Field(nullable=True, coerce=True)
    BLK: str = pa.Field(nullable=True, coerce=True)
    TOV: str = pa.Field(nullable=True, coerce=True)
    PF: str = pa.Field(nullable=True, coerce=True)
    PTS: str = pa.Field(nullable=False, coerce=True)

    class Config(pa.DataFrameModel.Config):
        strict = False  # API adds columns over time; pin what we consume, ignore the rest
        coerce = True  # GAME_ID comes back as float/object; normalize at the boundary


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
