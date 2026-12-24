"""F23: annex tables whose printed years are one off from their data are detected by rule, marked, and never corrected.

The rule tests are offline with small frames. The real cases (1T25, 1T26, 3T26 and two older annexes) run on the
workbooks of the repository's ``.cache`` when they are there, and on a real download with PYPEMEX_RUN_NETWORK=1.
"""
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.normalize.pemex_annexes import (
    YEAR_SHIFT_NOTE,
    normalize_annexes,
    shifted_row_indexes,
    year_shift_report,
)

CONCEPT = "crude_production_by_block_total"
DEFAULT_BOOKS = ["Anexos 4T19D.xls", "Anexos 4T20_D.xls", "Anexos 4T21D.xls", "Anexos 4T22D.xls", "Anexos 4T23_D.xlsx",
                 "Anexos 4T24_D.xls", "Anexos 4T25D.xls", "Anexo 4T25.xls", "Anexos 1T25.xls", "Anexos 2T25.xls",
                 "Anexos_3T25.xls", "Anexos 1T26.xls", "Anexos 2T26.xls", "Anexos 3T26.xls"]
REPO_CACHE = Path(__file__).resolve().parents[1] / ".cache" / "pemex_annexes"


def row(document, period, value, period_type="annual", concept=CONCEPT):
    return {"concept": concept, "currency": None, "period_type": period_type, "period": period, "value": value,
            "document": document, "page_or_table": "sheet 4: t | C9"}


def test_a_year_printed_one_behind_is_marked_and_the_others_are_not():
    rows = [row("audited", "2020", 1705.0), row("audited", "2021", 1756.0),
            row("later", "2021", 1756.0), row("later", "2022", 1784.0),
            row("stale", "2021", 1705.0), row("stale", "2022", 1756.0)]  # the figures of 2020 and 2021
    assert shifted_row_indexes(rows) == {4, 5}


def test_a_figure_no_other_annex_prints_is_not_a_shift():
    rows = [row("a", "2021", 1756.0), row("b", "2021", 1800.0)]  # a restatement, not a year shift
    assert shifted_row_indexes(rows) == set()
    assert shifted_row_indexes([row("only", "2021", 1.0)]) == set()  # nothing to compare with


def test_quarters_are_tested_against_the_same_quarter_of_the_adjacent_year():
    rows = [row("a", "2024Q1", 10.0, "quarter"), row("b", "2024Q1", 10.0, "quarter"),
            row("a", "2025Q1", 12.0, "quarter"), row("c", "2025Q1", 10.0, "quarter")]
    assert shifted_row_indexes(rows) == {3}  # c prints in 2025Q1 what a and b print in 2024Q1


def test_two_annexes_that_accuse_each_other_mark_the_one_more_contradicted():
    rows = [row("x", "2018", 5.0), row("y", "2018", 5.0),   # two annexes agree on 2018
            row("z", "2018", 7.0), row("z", "2019", 5.0),   # z prints 2018 = 7 and 2019 = 5
            row("w", "2019", 7.0)]                          # w prints 7 under 2019
    marked = shifted_row_indexes(rows)
    assert 2 in marked and 0 not in marked and 1 not in marked


def test_other_concepts_are_not_tested():
    rows = [row("a", "2021", 1.0, concept="ebitda"), row("b", "2021", 2.0, concept="ebitda"),
            row("c", "2022", 1.0, concept="ebitda")]
    assert shifted_row_indexes(rows) == set()


@pytest.fixture(scope="module")
def real_cells():
    missing = [n for n in DEFAULT_BOOKS if not (REPO_CACHE / n).exists()]
    if missing:
        pytest.skip(f"the repository cache has no copy of {missing}")
    return extract_annexes([REPO_CACHE / n for n in DEFAULT_BOOKS])[0]


def check_real_cases(cells):
    report = year_shift_report(cells)
    by_rule = {r: g for r, g in report.groupby("rule")}
    # 1T26 and 3T26: the table prints every year one behind; it is detected, not mapped, not corrected
    periods = by_rule["table_period"].set_index("document")
    assert set(periods.index) == {"Anexos 1T26.xls", "Anexos 3T26.xls"}
    assert periods.loc["Anexos 1T26.xls", ["printed", "expected", "rows_affected"]].tolist() == ["2025Q1", "2026Q1", 11]
    assert periods.loc["Anexos 3T26.xls", ["printed", "expected", "rows_affected"]].tolist() == ["2025Q3", "2026Q3", 13]
    assert set(periods["delivered"]) == {"no (table not mapped)"}
    # 1T25 (two annual columns) and two older annexes (one annual column each) print values of the year before
    values = by_rule["adjacent_year_value"].set_index("document")["rows_affected"].to_dict()
    assert values == {"Anexos 1T25.xls": 2, "Anexos 4T20_D.xls": 1, "Anexos 4T23_D.xlsx": 1}
    for policy in ("all", "latest"):
        frame = normalize_annexes(cells, policy)
        noted = frame[frame["page_or_table"].str.contains(YEAR_SHIFT_NOTE, regex=False)]
        assert frame.attrs["year_shift_rows"] == 4
        block = frame[(frame["concept"] == CONCEPT) & (frame["period_type"] == "annual")]
        # no delivered row of a shifted cell lacks the note, under either policy
        stale = block[((block["document"] == "Anexos 1T25.xls") & block["period"].isin(["2021", "2022"]))
                      | ((block["document"] == "Anexos 4T20_D.xls") & (block["period"] == "2016"))
                      | ((block["document"] == "Anexos 4T23_D.xlsx") & (block["period"] == "2018"))]
        assert stale["page_or_table"].str.contains(YEAR_SHIFT_NOTE, regex=False).all()
        assert set(noted["document"]) <= {"Anexos 1T25.xls", "Anexos 4T20_D.xls", "Anexos 4T23_D.xlsx"}
        if policy == "all":
            assert (noted["concept"] == CONCEPT).sum() == 4 and len(stale) == 4
        # the table of 1T26 and 3T26 never reaches the frame, so no shifted row arrives as latest
        assert not frame[frame["document"].isin(["Anexos 1T26.xls", "Anexos 3T26.xls"])
                         & (frame["concept"] == CONCEPT)].shape[0]
    # values and periods are the printed ones: 1T25 prints 2021 = 1,705.36 (the 2020 figure), kept as is
    frame = normalize_annexes(cells, "all")
    printed = frame[(frame["document"] == "Anexos 1T25.xls") & (frame["concept"] == CONCEPT)
                    & frame["period"].isin(["2021", "2022"])].set_index("period")["value"]
    assert printed["2021"] == pytest.approx(1705.364460, abs=1e-6) and printed["2022"] == pytest.approx(1756.409723, abs=1e-6)
    # the delivered default never carries a shifted 1T25 value: a later annex replaces them, and any left have the note
    latest = normalize_annexes(cells, "latest")
    leftover = latest[(latest["concept"] == CONCEPT) & (latest["period_type"] == "annual")]
    for r in leftover.itertuples():
        if r.document == "Anexos 1T25.xls":
            assert YEAR_SHIFT_NOTE in r.page_or_table


def test_real_cases_in_the_repository_cache(real_cells):
    check_real_cases(real_cells)


@pytest.mark.network
def test_real_cases_from_a_real_download(tmp_path):
    cells = pm.pemex_annexes_raw_cells(annexes=DEFAULT_BOOKS, cache_dir=tmp_path)
    check_real_cases(cells)
    shifts = pm.pemex_annexes_year_shifts(annexes=DEFAULT_BOOKS, cache_dir=tmp_path)
    assert shifts["rows_affected"].sum() == 11 + 13 + 4
    assert isinstance(shifts, pd.DataFrame)
