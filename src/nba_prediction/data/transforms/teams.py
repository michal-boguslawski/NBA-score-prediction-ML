import pandera.pandas as pa

from nba_prediction.domain.tables.raw import RawTeams
from nba_prediction.domain.tables.teams import Teams


@pa.check_types
def build_teams(raw_teams: pa.typing.DataFrame[RawTeams]) -> pa.typing.DataFrame[Teams]:
    df = raw_teams[["id", "full_name", "city", "state"]]
    df = df.drop_duplicates("id")
    return pa.typing.DataFrame[Teams](df)
