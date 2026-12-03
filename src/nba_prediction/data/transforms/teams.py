import pandera.pandas as pa

from nba_prediction.domain.pipeline import ValidationResult
from nba_prediction.domain.tables.raw import RawTeams
from nba_prediction.domain.tables.teams import Teams
from nba_prediction.utils import validate_and_quarantine


@pa.check_types
def build_teams(raw_teams: pa.typing.DataFrame[RawTeams]) -> ValidationResult:
    df = raw_teams[["id", "full_name", "city", "state"]]
    df = df.drop_duplicates("id")
    return validate_and_quarantine(df, Teams.to_schema())
