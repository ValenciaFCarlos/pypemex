"""WH-2a: the ``day`` period type and the ``cutoff_date`` column. Structure only: no figure, no network."""
import pandas as pd
import pytest

from pypemex import schema
from pypemex.normalize.cutoff import annex_cutoff, last_iso_date, month_end, statement_cutoff

_ROW = {
    "date": "2026-01-05", "period": "2026-01-05", "period_type": "day", "concept": "c", "original_label": "c",
    "unit": "u", "currency": "MXN", "value": 1.0, "source": "s", "document": "d", "page_or_table": "p",
    "version": "v", "derived": False, "attribution": "", "cutoff_date": "2026-01-06",
}


def test_every_period_type_validates_including_day():
    assert "day" in schema.PERIOD_TYPES
    for kind in schema.PERIOD_TYPES:
        schema.validate_frame(schema.make_frame([{**_ROW, "period_type": kind}]))


def test_unknown_period_type_is_still_rejected():
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(schema.make_frame([{**_ROW, "period_type": "week"}]))


def test_fifteen_columns_and_cutoff_date_is_last_and_a_datetime():
    assert len(schema.COLUMNS) == 15 and schema.COLUMNS[-1] == "cutoff_date" and schema.COLUMNS[-2] == "attribution"
    assert schema.COLUMN_DTYPES["cutoff_date"] == schema.COLUMN_DTYPES["date"] == "datetime64[ns]"
    frame = schema.make_frame([_ROW])
    assert pd.api.types.is_datetime64_any_dtype(frame["cutoff_date"])


def test_a_row_without_cutoff_date_gets_nat_and_a_frame_without_the_column_is_rejected():
    row = {k: v for k, v in _ROW.items() if k != "cutoff_date"}
    frame = schema.make_frame([row])
    assert frame["cutoff_date"].isna().all()
    schema.validate_frame(frame)
    with pytest.raises(schema.SchemaError):
        schema.validate_frame(frame.drop(columns=["cutoff_date"]))


def test_cutoff_rules_per_source_read_only_names_and_versions():
    assert annex_cutoff("Anexos 4T25D.xls") == pd.Timestamp("2025-12-31")
    assert annex_cutoff("Anexos_3T25.xls") == pd.Timestamp("2025-09-30")
    assert annex_cutoff("101231_tablas_e.xls") == pd.Timestamp("2010-12-31")
    assert pd.isna(annex_cutoff("unknown.xls"))
    assert statement_cutoff("E.F. Consolidados 2025.pdf") == pd.Timestamp("2025-12-31")
    assert statement_cutoff("x.pdf", "statements-2024-2026-04-27") == pd.Timestamp("2024-12-31")
    assert pd.isna(statement_cutoff("x.pdf", ""))
    assert last_iso_date("bdi-INDI08-2026-12-21") == pd.Timestamp("2026-12-21")
    assert pd.isna(last_iso_date("")) and pd.isna(last_iso_date(None))
    assert month_end("2026-10") == pd.Timestamp("2026-10-31") and pd.isna(month_end("x"))


def test_a_derived_row_takes_the_newest_cutoff_of_its_inputs_and_none_without_the_column():
    from pypemex import calculations as calc
    rows = [{**_ROW, "period_type": "annual", "period": str(y), "date": f"{y}-12-31", "concept": "contributions_input",
             "unit": "millions", "value": 1.0, "cutoff_date": f"{y + 1}-03-01"} for y in (2023, 2024)]
    frame = schema.make_frame([{**r, "concept": "federal_government_contributions"} for r in rows])
    result = calc.calculate(frame, ["contributions_cumulative"], params={"first_year": 2023, "last_year": 2024})
    assert len(result) == 1 and result["cutoff_date"].iloc[0] == pd.Timestamp("2025-03-01")
    schema.validate_frame(result[list(schema.COLUMNS)])
    old = frame.drop(columns=["cutoff_date"])      # a frame built before the column existed still calculates
    assert calc.calculate(old, ["contributions_cumulative"], params={"first_year": 2023, "last_year": 2024})["cutoff_date"].isna().all()
