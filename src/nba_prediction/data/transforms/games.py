import pandas as pd
import pandera.pandas as pa

from nba_prediction.domain.tables.games import TeamGames
from nba_prediction.domain.tables.raw import RawLeagueGameLog


@pa.check_types
def build_team_games(raw: pa.typing.DataFrame[RawLeagueGameLog]) -> pa.typing.DataFrame[TeamGames]:
    # use league_game_log
    df = raw
    df["GAME_DATE"] = pd.to_datetime(
        df["GAME_DATE"],
        format="%Y-%m-%d",
        errors="raise",
    )
    df["is_home"] = df["MATCHUP"].str.contains("vs.")
    df = raw[["GAME_ID", "TEAM_ID", "is_home", "GAME_DATE", "season", "season_type"]].rename(
        {"GAME_ID": "game_id", "TEAM_ID": "team_id", "GAME_DATE": "game_date"},
        axis=1,
    )
    paired = df.merge(df[["game_id", "team_id"]], on="game_id", suffixes=("", "_opp"))
    paired = paired[paired["team_id"] != paired["team_id_opp"]]
    paired = paired.rename({"team_id_opp": "opponent_id"}, axis=1)
    return pa.typing.DataFrame[TeamGames](paired)
