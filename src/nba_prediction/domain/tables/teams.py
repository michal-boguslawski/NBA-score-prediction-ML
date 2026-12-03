import pandera.pandas as pa


class Teams(pa.DataFrameModel):
    id: int = pa.Field(nullable=False, coerce=True)
    full_name: str = pa.Field(nullable=False, coerce=True)
    city: str = pa.Field(nullable=False, coerce=True)
    state: str = pa.Field(nullable=False, coerce=True)

    class Config(pa.DataFrameModel.Config):
        strict = True  # no unexpected columns
        coerce = True
        unique = ["id"]
