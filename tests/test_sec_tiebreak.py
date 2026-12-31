"""WH-2c: two SEC documents filed the same day: "latest" keeps the highest accession number. Structure only, no real figure."""
import pandas as pd

from pypemex.catalog.concepts import CONCEPTS, SOURCE_TAXONOMY
from pypemex.normalize.edgar import accession_order, normalize_facts

TAG = CONCEPTS[0].source_label


def fact(accn, form, filed, val):
    return {"taxonomy": SOURCE_TAXONOMY, "tag": TAG, "unit": "USD", "start": None, "end": "2018-06-30", "val": val,
            "accn": accn, "fy": 2018, "fp": "H1", "form": form, "filed": filed, "frame": None}


def latest(*facts):
    return normalize_facts(pd.DataFrame(facts), "latest")


def test_accession_order_is_year_then_sequence_and_unparseable_is_zero():
    assert accession_order("0001193125-18-350003") > accession_order("0001193125-18-349997")
    assert accession_order("0001193125-19-000001") > accession_order("0001193125-18-999999")
    assert accession_order("x") == accession_order("") == 0


def test_same_day_keeps_the_highest_accession_whatever_the_form():
    amended_high = latest(fact("0001-18-000002", "6-K/A", "2018-12-14", 1), fact("0001-18-000001", "6-K", "2018-12-14", 2))
    original_high = latest(fact("0001-18-000001", "6-K/A", "2018-12-14", 1), fact("0001-18-000002", "6-K", "2018-12-14", 2))
    assert amended_high["document"].tolist() == ["0001-18-000002"] and original_high["document"].tolist() == ["0001-18-000002"]


def test_same_day_with_the_same_value_gives_one_row_and_all_keeps_both():
    facts = [fact("0001-18-000001", "6-K", "2018-12-14", 1), fact("0001-18-000002", "6-K/A", "2018-12-14", 1)]
    assert len(latest(*facts)) == 1 and len(normalize_facts(pd.DataFrame(facts), "all")) == 2


def test_a_later_filing_day_wins_over_a_higher_accession_of_an_earlier_day():
    kept = latest(fact("0001-18-000009", "6-K", "2018-12-14", 1), fact("0001-19-000001", "6-K", "2019-01-10", 2))
    assert kept["document"].tolist() == ["0001-19-000001"]
