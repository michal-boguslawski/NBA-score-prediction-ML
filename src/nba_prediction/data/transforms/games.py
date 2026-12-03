import pandas as pd
import pandera.pandas as pa

from nba_prediction.domain.pipeline import ValidationResult
from nba_prediction.domain.tables.games import TeamGames
from nba_prediction.domain.tables.raw import RawLeagueGameLog
from nba_prediction.utils import validate_and_quarantine


@pa.check_types
def build_team_games(raw: pa.typing.DataFrame[RawLeagueGameLog]) -> ValidationResult:
    # use league_game_log
    df = raw.copy()
    columns_to_include = [
        "GAME_ID",
        "TEAM_ID",
        "GAME_DATE",
        "WL",
        "MIN",
        "FGM",
        "FGA",
        "FG3M",
        "FG3A",
        "FTM",
        "FTA",
        "OREB",
        "DREB",
        "REB",
        "AST",
        "STL",
        "BLK",
        "TOV",
        "PF",
        "PTS",
        "PLUS_MINUS",
        "season",
        "season_type",
        "is_home",
    ]
    df["GAME_DATE"] = pd.to_datetime(
        df["GAME_DATE"],
        format="%Y-%m-%d",
        errors="raise",
    )
    df["is_home"] = df["MATCHUP"].str.contains("vs.")
    df = df[columns_to_include].rename(
        {column: column.lower() for column in columns_to_include},
        axis=1,
    )
    paired = df.merge(df[["game_id", "team_id"]], on="game_id", suffixes=("", "_opp"))
    paired = paired[paired["team_id"] != paired["team_id_opp"]]
    paired = paired.rename({"team_id_opp": "opponent_id"}, axis=1)
    return validate_and_quarantine(paired, TeamGames.to_schema())
