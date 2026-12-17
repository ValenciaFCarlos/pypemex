import pandas as pd
import pytest

from pypemex.validate import TABLE_REGISTRY_COLUMNS, coverage_report


def test_coverage_counts_per_document():
    registry = pd.DataFrame(
        [
            ("doc_a", "t1", True, True, True, ""),
            ("doc_a", "t2", True, False, False, ""),
            ("doc_a", "t3", False, False, False, "scanned image"),
            ("doc_b", "t1", True, True, False, ""),
        ],
        columns=list(TABLE_REGISTRY_COLUMNS),
    )
    report = coverage_report(registry).set_index("document")
    assert report.loc["doc_a"].tolist() == [3, 2, 1, 1, 1]
    assert report.loc["doc_b"].tolist() == [1, 1, 1, 0, 0]


def test_coverage_empty_registry():
    report = coverage_report(pd.DataFrame(columns=list(TABLE_REGISTRY_COLUMNS)))
    assert report.empty


def test_coverage_requires_registry_columns():
    with pytest.raises(ValueError):
        coverage_report(pd.DataFrame({"document": ["a"]}))
