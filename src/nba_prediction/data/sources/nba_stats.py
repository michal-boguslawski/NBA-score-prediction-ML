from typing import Literal

import pandas as pd
import pandera.pandas as pa
from nba_api.stats.endpoints.leaguegamelog import LeagueGameLog
from nba_api.stats.library.parameters import Season, SeasonTypeAllStar

from nba_prediction.data.sources.base import DataSource


class NBAStatsSource(DataSource):
    source_name = "nba_api"

    def fetch_schedule(
        self, season: str, season_type: str = SeasonTypeAllStar.regular
    ) -> pa.typing.Series[str]:
        logs = LeagueGameLog(
            season=season,
            season_type_all_star=season_type,
            timeout=60,
        )
        return pa.typing.Series[str](
            logs.league_game_log.get_data_frame()["GAME_ID"].drop_duplicates()
        )

    def fetch_stats(
        self,
        season: str,
        season_type: str,
        game_ids: pd.Series | None = None,
        endpoint: Literal["league_game_log"] = "league_game_log",
    ) -> pa.typing.DataFrame:
        game_logs = LeagueGameLog(
            season=season,
            season_type_all_star=season_type,
            timeout=60,
        ).league_game_log.get_data_frame()
        if game_ids is not None:
            game_logs = game_logs[game_logs["GAME_ID"].isin(game_ids)]

        return pa.typing.DataFrame(game_logs)


if __name__ == "__main__":
    print(Season.current_season)
