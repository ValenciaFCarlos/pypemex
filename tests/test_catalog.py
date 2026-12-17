import pytest

from pypemex.catalog import CONCEPTS, get_concept, load_catalog


def test_catalog_loads():
    catalog = load_catalog()
    assert list(catalog.columns) == ["canonical_name", "source_label", "source", "note"]
    assert len(catalog) == len(CONCEPTS) == 15


def test_canonical_names_are_unique_english_identifiers():
    names = [c.canonical_name for c in CONCEPTS]
    assert len(names) == len(set(names))
    assert all(n.isascii() and n == n.lower() and " " not in n for n in names)


def test_source_labels_kept_as_published():
    assert get_concept("net_profit_loss").source_label == "ProfitLoss"
    assert get_concept("equity").source_label == "Equity"
    assert get_concept("finance_costs").source_label == "FinanceCosts"


def test_unknown_concept():
    with pytest.raises(KeyError):
        get_concept("not_a_concept")
