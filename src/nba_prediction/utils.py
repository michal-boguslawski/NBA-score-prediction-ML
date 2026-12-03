import copy
import hashlib
import typing
from collections.abc import Callable
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from pathlib import Path
from types import UnionType
from typing import Any, Union

import pandas as pd
import pandera.pandas as pa
import pyarrow as pya
import pyarrow.parquet as pq

from nba_prediction.domain.pipeline import ValidationResult


def append_to_parquet(
    file_path: Path, data: dict[str, Any] | list[dict[str, Any]], schema: pya.Schema | None = None
) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)

    rows = [data] if isinstance(data, dict) else data
    new_table = pya.Table.from_pylist(rows, schema=schema)

    if file_path.exists():
        existing_table = pq.read_table(file_path)
        new_table = pya.concat_tables([existing_table, new_table])

    pq.write_table(new_table, file_path)


def calculate_sha256(file_path: Path | None) -> str | None:
    if file_path is None or not file_path.exists():
        return
    sha256 = hashlib.sha256()

    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def arrow_type(tp) -> pya.DataType:
    if tp is Any:
        raise TypeError("Any is not supported in Arrow schemas")

    origin = typing.get_origin(tp)

    if origin in (Union, UnionType) and type(None) in typing.get_args(tp):
        return arrow_type(next(a for a in typing.get_args(tp) if a is not type(None)))

    if origin is list:
        return pya.list_(arrow_type(typing.get_args(tp)[0]))

    if is_dataclass(tp):
        return pya.struct(schema_from_dataclass(tp))

    if origin is dict:
        key_t, val_t = typing.get_args(tp)
        return pya.map_(arrow_type(key_t), arrow_type(val_t))

    return {
        int: pya.int64(),
        float: pya.float64(),
        str: pya.string(),
        bool: pya.bool_(),
        date: pya.date32(),
        datetime: pya.timestamp("us"),
    }[tp]


def schema_from_dataclass(cls) -> pya.Schema:
    hints = typing.get_type_hints(cls)
    return pya.schema([pya.field(f.name, arrow_type(hints[f.name])) for f in fields(cls)])


def load_files_from_series(
    read_fn: Callable[[Path, dict[str, str] | None], pd.DataFrame],
    paths: pd.Series,
    params: pd.Series,
) -> pd.DataFrame:
    if len(paths) == 0:
        return pd.DataFrame([])
    dfs = [read_fn(path, param) for path, param in zip(paths, params, strict=True)]
    return pd.concat(dfs, ignore_index=True)


def validate_and_quarantine(
    df: pd.DataFrame,
    schema: pa.DataFrameSchema,
) -> ValidationResult:
    if not df.index.is_unique:
        raise ValueError("DataFrame index must be unique")

    original = df.copy()

    schema = copy.copy(schema)
    schema.drop_invalid_rows = True
    valid = schema.validate(df, lazy=True)

    rejected = original.loc[~original.index.isin(valid.index)].copy()

    return ValidationResult(
        valid=valid,
        rejected=rejected,
    )
