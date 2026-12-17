import pytest

from pypemex.catalog import CONCEPTS, get_concept, load_catalog


def test_catalog_loads():
    catalog = load_catalog()
    assert list(catalog.columns) == ["canonical_name", "source_label", "source", "note"]
    assert len(catalog) == len(CONCEPTS) == 18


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


def test_cash_flow_labels_are_verified_xbrl_tags():
    assert get_concept("operating_cash_flow").source_label == "CashFlowsFromUsedInOperatingActivities"
    assert get_concept("investing_cash_flow").source_label == "CashFlowsFromUsedInInvestingActivities"
    assert get_concept("financing_cash_flow").source_label == "CashFlowsFromUsedInFinancingActivities"
    assert not any("UNVERIFIED" in c.source_label for c in CONCEPTS)


def test_borrowings_are_separate_concepts_without_a_sum():
    names = {c.canonical_name for c in CONCEPTS}
    assert {"short_term_borrowings", "long_term_borrowings",
            "current_portion_of_long_term_borrowings", "borrowings"} <= names
    assert not any("total" in n or "debt" in n for n in names)
