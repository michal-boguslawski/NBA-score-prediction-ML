from dataclasses import dataclass
from datetime import datetime


@dataclass
class Feature:
    feature_name: str
    table_name: str
    entity_keys: list[str]
    dtype: str
    version_id: str
    created_at: datetime
    description: str | None = None
