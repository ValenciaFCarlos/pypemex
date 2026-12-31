import pandas as pd
import pytest

import pypemex as pm
from pypemex import schema

EXPECTED_COLUMNS = [
    "date", "period", "period_type", "concept", "original_label", "unit",
    "currency", "value", "source", "document", "page_or_table", "version",
    "derived", "attribution", "cutoff_date",
]


def _row(**overrides):
    row = {
        "date": "2025-12-31", "period": "2025", "period_type": "cumulative",
        "concept": "revenue", "original_label": "Revenue", "unit": "thousand",
        "currency": "MXN", "value": 1.5, "source": "SEC EDGAR",
        "document": "20-F 2025", "page_or_table": "p. 1", "version": "1",
        "derived": False, "attribution": schema.ATTRIBUTION_PEMEX,
        "cutoff_date": "2026-03-31",
    }
    row.update(overrides)
    return row


def test_unified_columns_and_order():
    assert list(schema.COLUMNS) == EXPECTED_COLUMNS
    assert list(schema.make_frame().columns) == EXPECTED_COLUMNS


def test_unified_types():
    frame = schema.make_frame([_row()])
    assert pd.api.types.is_datetime64_any_dtype(frame["date"])
    assert pd.api.types.is_datetime64_any_dtype(frame["cutoff_date"])
    assert pd.api.types.is_float_dtype(frame["value"])
    assert pd.api.types.is_bool_dtype(frame["derived"])
    for column in ["period", "period_type", "concept", "original_label", "unit",
                   "currency", "source", "document", "page_or_table", "version",
                   "attribution"]:
        assert pd.api.types.is_string_dtype(frame[column]), column
    schema.validate_frame(frame)


def test_empty_frame_is_valid():
    schema.validate_frame(schema.make_frame())


def test_attribution_has_required_phrases():
    assert "proporcionada por PEMEX" in pm.ATTRIBUTION_PEMEX
    assert "provided by PEMEX" in pm.ATTRIBUTION_PEMEX


def test_rejects_missing_column():
    frame = schema.make_frame([_row()]).drop(columns=["unit"])
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(frame)


def test_rejects_bad_period_type():
    frame = schema.make_frame([_row(period_type="monthly")])
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(frame)


def test_rejects_wrong_dtype():
    frame = schema.make_frame([_row()])
    frame["value"] = frame["value"].astype("string")
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(frame)


def test_derived_rows_need_calc_prefix():
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(schema.make_frame([_row(derived=True)]))
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(schema.make_frame([_row(concept="calc_margin")]))
    schema.validate_frame(schema.make_frame([_row(concept="calc_margin", derived=True)]))


def test_raw_layer_schema():
    assert list(schema.RAW_COLUMNS) == [
        "document", "page_or_sheet", "position", "raw_label", "raw_value",
    ]
    frame = schema.make_raw_frame([{
        "document": "Anexos 4T25D.xlsx", "page_or_sheet": "sheet 31",
        "position": "B7", "raw_label": "EBITDA", "raw_value": "1,234",
    }])
    schema.validate_raw_frame(frame)
    with pytest.raises(schema.SchemaError):
        schema.validate_raw_frame(frame.drop(columns=["raw_value"]))
