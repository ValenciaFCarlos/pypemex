"""WH-2a: the ``day`` period type and the ``cutoff_date`` column. Structure only: no figure, no network."""
import pandas as pd
import pytest

from pypemex import schema
from pypemex.normalize.cutoff import downloaded_on, iso_date, last_iso_date
from pypemex.normalize.edgar import normalize_facts
from pypemex.normalize.shcp import normalize_shcp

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


def test_cutoff_is_the_download_date_of_the_document_and_nat_when_unknown():
    documents = pd.Series(["a.xls", "b.xls", "c.xls", "a.xls"])
    result = downloaded_on(documents, {"a.xls": "2026-12-17", "b.xls": "not a date"})
    assert result.dtype == "datetime64[ns]"
    assert result.iloc[0] == result.iloc[3] == pd.Timestamp("2026-12-17") and result.iloc[1:3].isna().all()
    assert downloaded_on(documents, None).isna().all() and downloaded_on(documents.iloc[:0], {}).empty
    assert iso_date("2026-12-17") == pd.Timestamp("2026-12-17") and pd.isna(iso_date("")) and pd.isna(iso_date(None))
    assert last_iso_date("bdi-INDI08-2026-12-21") == pd.Timestamp("2026-12-21")
    assert pd.isna(last_iso_date("")) and pd.isna(last_iso_date(None))


def test_sec_rows_take_the_download_date_not_the_filing_date():
    raw = pd.DataFrame([{"taxonomy": "us-gaap", "tag": "x", "unit": "USD", "start": None, "end": "2025-12-31", "val": 1,
                         "accn": "0001", "fy": 2025, "fp": "FY", "form": "20-F", "filed": "2026-04-27"}])
    assert normalize_facts(raw).empty                      # a tag outside the catalog gives no row; the rule is checked below
    from pypemex.catalog.concepts import CONCEPTS, SOURCE_TAXONOMY
    raw = raw.assign(taxonomy=SOURCE_TAXONOMY, tag=CONCEPTS[0].source_label)
    kept = normalize_facts(raw, downloaded="2026-12-17")
    assert len(kept) == 1 and kept["cutoff_date"].iloc[0] == pd.Timestamp("2026-12-17") and kept["version"].iloc[0] == "2026-04-27"
    assert normalize_facts(raw)["cutoff_date"].isna().all()


def test_shcp_rows_take_the_download_date_of_the_csv():
    from pypemex.extract.shcp import ShcpCell
    cell = ShcpCell(document="f.csv", line=1, key="K", label="l", sector="s", base="b", year=2026, month=10, value=1.0,
                    unit="Miles de Pesos", period_end="2026-10")
    frame = normalize_shcp([cell], {"f.csv": "v"}, {"f.csv": "2026-12-21"})
    assert frame["cutoff_date"].iloc[0] == pd.Timestamp("2026-12-21")
    assert normalize_shcp([cell], {"f.csv": "v"})["cutoff_date"].isna().all()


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
