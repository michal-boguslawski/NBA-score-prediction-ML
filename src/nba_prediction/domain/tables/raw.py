from datetime import UTC, datetime

import pandera.pandas as pa


class RawLeagueGameLog(pa.DataFrameModel):
    """Preconditions: exactly the columns build_team_games consumes."""

    SEASON_ID: int = pa.Field(nullable=False, coerce=True)
    TEAM_ID: int = pa.Field(nullable=False, coerce=True)
    TEAM_ABBREVIATION: str = pa.Field(nullable=True, coerce=True)
    TEAM_NAME: str = pa.Field(nullable=True, coerce=True)
    GAME_ID: int = pa.Field(nullable=False, coerce=True)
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


class RawTeams(pa.DataFrameModel):
    id: int = pa.Field(nullable=False, coerce=True)
    full_name: str = pa.Field(nullable=False, coerce=True)
    abbreviation: str = pa.Field(nullable=False, coerce=True, str_length=3)
    nickname: str = pa.Field(nullable=False, coerce=True)
    city: str = pa.Field(nullable=False, coerce=True)
    state: str = pa.Field(nullable=False, coerce=True)
    year_founded: int = pa.Field(nullable=False, coerce=True, le=datetime.now(UTC).year, gt=1900)

    class Config(pa.DataFrameModel.Config):
        strict = True
        coerce = True
