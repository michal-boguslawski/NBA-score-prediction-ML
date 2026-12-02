from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import pandera.pandas as pa


@dataclass(frozen=True)
class TableSource:
    layer: Literal["raw", "interim", "processed"]
    name: str  # endpoint name for raw, table name otherwise
    filters: dict[str, str] | None = None
    schema_version: str | None = None


@dataclass(frozen=True)
class TableSpec:
    name: str
    sources: dict[str, TableSource]
    transform: Callable[..., pa.typing.DataFrame]
    layer: str
