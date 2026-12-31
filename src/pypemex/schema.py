"""Unified long format and raw-layer schema.

Every dato pypemex publishes is one row of the unified long format. The raw
layer keeps what the documents say, uninterpreted, one row per cell.
"""
from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

# Allowed values of the ``period_type`` column.
#   month      a flow over one calendar month (the SHCP publishes monthly)
#   quarter    a flow over about three months
#   cumulative a flow accumulated since the start of the year (6 or 9 months)
#   annual     a flow over about one year
#   instant    a balance at a closing date (no start date in the source)
#   day        a figure for one calendar day (daily series)
PERIOD_TYPES = ("month", "quarter", "cumulative", "annual", "instant", "day")

# Derived results (written only by pypemex.calculations) must use this prefix.
DERIVED_PREFIX = "calc_"

# Attribution for Pemex data. The Spanish phrase is required literally.
ATTRIBUTION_PEMEX = (
    "Información proporcionada por PEMEX / Information provided by PEMEX"
)

# Unified long format: column name -> pandas dtype. Order matters.
# ``cutoff_date`` is the date pypemex downloaded the source document of the row (``download_date`` in the manifest);
# NaT when none is recorded (see pypemex.normalize.cutoff).
COLUMN_DTYPES = {
    "date": "datetime64[ns]",
    "period": "string",
    "period_type": "string",
    "concept": "string",
    "original_label": "string",
    "unit": "string",
    "currency": "string",
    "value": "float64",
    "source": "string",
    "document": "string",
    "page_or_table": "string",
    "version": "string",
    "derived": "bool",
    "attribution": "string",
    "cutoff_date": "datetime64[ns]",
}
COLUMNS = tuple(COLUMN_DTYPES)

# Raw layer: one row per cell or datum, nothing interpreted.
RAW_COLUMN_DTYPES = {
    "document": "string",
    "page_or_sheet": "string",
    "position": "string",
    "raw_label": "string",
    "raw_value": "string",
}
RAW_COLUMNS = tuple(RAW_COLUMN_DTYPES)

_DTYPE_CHECKS = {
    "datetime64[ns]": pd.api.types.is_datetime64_any_dtype,
    "string": pd.api.types.is_string_dtype,
    "float64": pd.api.types.is_float_dtype,
    "bool": pd.api.types.is_bool_dtype,
}


class SchemaError(ValueError):
    """A DataFrame does not follow the pypemex schema."""


def _build(rows: Iterable[dict], dtypes: dict[str, str]) -> pd.DataFrame:
    frame = pd.DataFrame(list(rows), columns=list(dtypes))
    return frame.astype(dtypes)


def _check(frame: pd.DataFrame, dtypes: dict[str, str]) -> None:
    missing = [c for c in dtypes if c not in frame.columns]
    extra = [c for c in frame.columns if c not in dtypes]
    if missing or extra:
        raise SchemaError(f"columns differ: missing={missing}, unexpected={extra}")
    for column, dtype in dtypes.items():
        if not _DTYPE_CHECKS[dtype](frame[column]):
            raise SchemaError(
                f"column '{column}' must be {dtype}, found {frame[column].dtype}"
            )


def make_frame(rows: Iterable[dict] = ()) -> pd.DataFrame:
    """Build a typed DataFrame in the unified long format."""
    return _build(rows, COLUMN_DTYPES)


def validate_frame(frame: pd.DataFrame) -> None:
    """Raise SchemaError unless ``frame`` follows the unified long format."""
    _check(frame, COLUMN_DTYPES)
    bad = set(frame["period_type"].dropna()) - set(PERIOD_TYPES)
    if bad:
        raise SchemaError(f"period_type must be one of {PERIOD_TYPES}, found {sorted(bad)}")
    prefixed = frame["concept"].astype("string").str.startswith(DERIVED_PREFIX).fillna(False)
    if (frame["derived"] & ~prefixed).any():
        raise SchemaError(f"derived rows must have a concept starting with '{DERIVED_PREFIX}'")
    if (~frame["derived"] & prefixed).any():
        raise SchemaError(f"only derived rows may use the '{DERIVED_PREFIX}' prefix")


def make_raw_frame(rows: Iterable[dict] = ()) -> pd.DataFrame:
    """Build a typed DataFrame for the raw layer."""
    return _build(rows, RAW_COLUMN_DTYPES)


def validate_raw_frame(frame: pd.DataFrame) -> None:
    """Raise SchemaError unless ``frame`` follows the raw-layer schema."""
    _check(frame, RAW_COLUMN_DTYPES)
