from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

import pandas as pd

type LayerTypes = Literal["raw", "interim", "processed"]


@dataclass
class ValidationResult:
    valid: pd.DataFrame
    rejected: pd.DataFrame


@dataclass(frozen=True)
class TableSource:
    layer: LayerTypes
    name: str  # endpoint name for raw, table name otherwise
    filters: dict[str, str] | None = None
    schema_version: str | None = None


@dataclass(frozen=True)
class TableSpec:
    name: str
    sources: dict[str, TableSource]
    transform: Callable[..., ValidationResult]
    layer: LayerTypes
    register_features: bool = True
    params: dict[str, Any] | None = None
