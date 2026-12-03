from abc import ABC, abstractmethod

import pandas as pd
import pandera.pandas as pa


class DataSource(ABC):
    source_name: str

    @abstractmethod
    def fetch_schedule(self, season: str, season_type: str) -> pa.typing.Series[str]: ...

    @abstractmethod
    def fetch_stats(
        self, season: str, season_type: str, game_ids: pd.Series | str, *args, **kwargs
    ) -> pa.typing.DataFrame: ...
