import hashlib
import typing
from collections.abc import Callable
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from pathlib import Path
from types import UnionType
from typing import Any, Union

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def append_to_parquet(
    file_path: Path, data: dict[str, Any] | list[dict[str, Any]], schema: pa.Schema | None = None
) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)

    rows = [data] if isinstance(data, dict) else data
    new_table = pa.Table.from_pylist(rows, schema=schema)

    if file_path.exists():
        existing_table = pq.read_table(file_path)
        new_table = pa.concat_tables([existing_table, new_table])

    pq.write_table(new_table, file_path)


def calculate_sha256(file_path: Path | None) -> str | None:
    if file_path is None or not file_path.exists():
        return
    sha256 = hashlib.sha256()

    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def arrow_type(tp) -> pa.DataType:
    if tp is Any:
        raise TypeError("Any is not supported in Arrow schemas")

    origin = typing.get_origin(tp)

    if origin in (Union, UnionType) and type(None) in typing.get_args(tp):
        return arrow_type(next(a for a in typing.get_args(tp) if a is not type(None)))

    if origin is list:
        return pa.list_(arrow_type(typing.get_args(tp)[0]))

    if is_dataclass(tp):
        return pa.struct(schema_from_dataclass(tp))

    if origin is dict:
        key_t, val_t = typing.get_args(tp)
        return pa.map_(arrow_type(key_t), arrow_type(val_t))

    return {
        int: pa.int64(),
        float: pa.float64(),
        str: pa.string(),
        bool: pa.bool_(),
        date: pa.date32(),
        datetime: pa.timestamp("us"),
    }[tp]


def schema_from_dataclass(cls) -> pa.Schema:
    hints = typing.get_type_hints(cls)
    return pa.schema([pa.field(f.name, arrow_type(hints[f.name])) for f in fields(cls)])


def load_files_from_series(
    read_fn: Callable[[Path, dict[str, str] | None], pd.DataFrame],
    paths: pd.Series,
    params: pd.Series,
) -> pd.DataFrame:
    if len(paths) == 0:
        return pd.DataFrame([])
    dfs = [read_fn(path, param) for path, param in zip(paths, params, strict=True)]
    return pd.concat(dfs, ignore_index=True)
