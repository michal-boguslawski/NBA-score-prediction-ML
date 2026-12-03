from abc import ABC, abstractmethod

import pandas as pd


class DataSource(ABC):
    source_name: str

    @abstractmethod
    def fetch_schedule(self, season: str, season_type: str) -> pd.Series: ...

    @abstractmethod
    def fetch_stats(
        self, season: str, season_type: str, game_ids: pd.Series | str, *args, **kwargs
    ) -> pd.DataFrame: ...

    @abstractmethod
    def fetch_teams(self) -> pd.DataFrame: ...
