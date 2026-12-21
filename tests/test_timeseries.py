"""pypemex.series: one concept of a unified frame as a plot-ready series. It selects; it never sums, fills or chooses.
Synthetic frames test each rule; the fixtures of the annexes, BDI and SHCP test it on real published rows."""
import socket
import warnings
from pathlib import Path

import pandas as pd
import pytest

import pypemex as pm
from pypemex.extract.pemex_annexes import extract_annexes
from pypemex.extract.pemex_bdi import extract_bdi_table
from pypemex.extract.shcp import extract_shcp
from pypemex.normalize.pemex_annexes import normalize_annexes
from pypemex.normalize.pemex_bdi import normalize_bdi
from pypemex.normalize.shcp import normalize_shcp
from pypemex.schema import SchemaError, make_frame, validate_frame
from test_pemex_annexes import BOOK_3T26, BOOK_4T25, book_bytes

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *args, **kwargs):
        raise AssertionError("network access attempted in an offline test")

    monkeypatch.setattr(socket.socket, "connect", refuse)


def row(period, value, concept="net_result", period_type="annual", unit="millions", currency="MXN",
        source="pemex_annexes", document="A.xls", version="v1", month=12):
    year = int(period[:4])
    return {"date": pd.Timestamp(year=year, month=month, day=28), "period": period, "period_type": period_type,
            "concept": concept, "original_label": "label", "unit": unit, "currency": currency, "value": value,
            "source": source, "document": document, "page_or_table": "t", "version": version, "derived": False,
            "attribution": pm.ATTRIBUTION_PEMEX}


def frame(*rows):
    return make_frame(rows)


# ---- the rules, on synthetic frames ---------------------------------------------------------------------------

def test_one_row_per_period_sorted_by_date_with_value_unit_source_and_version():
    out = pm.series(frame(row("2024", -5.0), row("2022", 7.0), row("2023", 1.0), row("2023", 99.0, concept="other")),
                    "net_result")
    assert list(out["period"]) == ["2022", "2023", "2024"] and list(out["value"]) == [7.0, 1.0, -5.0]
    assert {"value", "unit", "source", "version", "document", "date", "currency", "period_type"} <= set(out.columns)
    assert out.index.tolist() == [0, 1, 2]
    validate_frame(out)                                                   # still the unified format


def test_nothing_is_added_filled_or_converted():
    out = pm.series(frame(row("2019", 1.0), row("2022", 4.0)), "net_result")
    assert list(out["period"]) == ["2019", "2022"] and list(out["value"]) == [1.0, 4.0]   # no 2020, 2021, no sum


def test_filters_by_currency_period_type_source_and_years():
    f = frame(row("2024", 1.0, currency="MXN"), row("2024", 2.0, currency="USD", unit="units"),
              row("2024Q4", 3.0, period_type="quarter"), row("2023", 4.0, source="sec", unit="units"),
              row("2025", 5.0), row("2022", 6.0))
    assert list(pm.series(f, "net_result", currency="USD")["value"]) == [2.0]
    assert list(pm.series(f, "net_result", period_type="quarter")["value"]) == [3.0]
    assert list(pm.series(f, "net_result", source="sec")["value"]) == [4.0]
    assert list(pm.series(f, "net_result", currency="MXN", period_type="annual", source="pemex_annexes",
                          from_year=2024, to_year=2025)["period"]) == ["2024", "2025"]
    assert list(pm.series(f, "net_result", currency=["MXN"], period_type=["annual"], source=["pemex_annexes"],
                          from_year=2022, to_year=2022)["value"]) == [6.0]


def test_two_rows_for_one_period_raise_with_their_sources_and_values_not_a_silent_choice():
    f = frame(row("2023", 15792.23, document="4T23.xlsx", version="a"),
              row("2023", 12678.91, document="4T24.xls", version="b"), row("2024", 1.0))
    with pytest.raises(ValueError) as error:
        pm.series(f, "net_result")
    message = str(error.value)
    assert "2023" in message and "15792.2" in message and "12678.9" in message
    assert "4T23.xlsx" in message and "4T24.xls" in message and "version a" in message and "on_conflict" in message


def test_on_conflict_all_returns_every_row_with_its_source_and_chooses_none():
    f = frame(row("2023", 15792.23, document="4T23.xlsx"), row("2023", 12678.91, document="4T24.xls"), row("2024", 1.0))
    out = pm.series(f, "net_result", on_conflict="all")
    assert sorted(out[out["period"] == "2023"]["value"]) == [12678.91, 15792.23]
    assert set(out[out["period"] == "2023"]["document"]) == {"4T23.xlsx", "4T24.xls"} and len(out) == 3


def test_a_filter_can_resolve_the_conflict():
    f = frame(row("2023", 1.0, document="A.xls"), row("2023", 2.0, document="B.xls", source="sec", unit="units"))
    with pytest.raises(ValueError):
        pm.series(f, "net_result")
    assert list(pm.series(f, "net_result", source="sec")["value"]) == [2.0]


def test_mixed_unit_currency_or_period_type_is_an_error_even_without_a_repeated_period():
    f = frame(row("2023", 1.0), row("2024", 2.0, currency="USD", unit="units"))
    with pytest.raises(ValueError, match="currency"):
        pm.series(f, "net_result")
    g = frame(row("2024", 1.0), row("2024Q4", 2.0, period_type="quarter"))
    with pytest.raises(ValueError, match="period_type"):
        pm.series(g, "net_result")
    assert len(pm.series(g, "net_result", on_conflict="all")) == 2


def test_identical_rows_are_one_row():
    out = pm.series(frame(row("2024", 1.0), row("2024", 1.0)), "net_result")
    assert len(out) == 1


def test_an_unknown_concept_or_filter_value_is_a_clear_error_not_an_empty_result():
    f = frame(row("2024", 1.0))
    with pytest.raises(ValueError, match="similar"):
        pm.series(f, "net_resul")
    with pytest.raises(ValueError, match="currency.*EUR"):
        pm.series(f, "net_result", currency="EUR")
    with pytest.raises(ValueError, match="source"):
        pm.series(f, "net_result", source="nope")
    with pytest.raises(ValueError, match="on_conflict"):
        pm.series(f, "net_result", on_conflict="first")
    assert pm.series(f, "net_result", from_year=2030).empty                   # a year range with no data is just empty


def test_a_frame_that_is_not_the_unified_format_is_rejected():
    with pytest.raises(SchemaError):
        pm.series(pd.DataFrame({"concept": ["x"]}), "x")


def test_the_series_function_lives_in_the_core():
    import pypemex.timeseries as module
    assert "import pypemex.calculations" not in Path(module.__file__).read_text(encoding="utf-8")


# ---- real published rows (offline fixtures) -----------------------------------------------------------------

@pytest.fixture(scope="module")
def annexes_all(tmp_path_factory):
    folder = tmp_path_factory.mktemp("books")
    for name in (BOOK_4T25, BOOK_3T26):
        (folder / name).write_bytes(book_bytes(name))
    cells = extract_annexes([folder / BOOK_4T25, folder / BOOK_3T26])[0]
    return normalize_annexes(cells, "all")


def test_real_annex_rows_with_two_presentations_raise_unless_filtered_or_asked_for_all(annexes_all):
    concept = "total_financial_debt"
    rows = annexes_all[(annexes_all["concept"] == concept) & (annexes_all["currency"] == "MXN")
                       & (annexes_all["period_type"] == "instant")]
    twice = rows[rows.duplicated("period", keep=False)]
    assert not twice.empty, "the fixtures no longer hold a period printed by two annexes"
    with pytest.raises(ValueError, match="does not choose"):
        pm.series(annexes_all, concept, currency="MXN", period_type="instant")
    everything = pm.series(annexes_all, concept, currency="MXN", period_type="instant", on_conflict="all")
    assert len(everything) == len(rows.drop_duplicates())
    book = sorted(set(twice["document"]))[0]
    out = pm.series(annexes_all[annexes_all["document"] == book], concept, currency="MXN", period_type="instant")
    assert out["period"].is_unique and set(out["document"]) == {book}
    for r in out.itertuples():
        assert r.value == rows[(rows["document"] == book) & (rows["period"] == r.period)]["value"].iloc[0]


def test_real_annual_net_result_is_as_printed(annexes_all):
    latest = annexes_all.drop_duplicates(["concept", "period", "period_type", "currency"], keep="last")
    out = pm.series(latest, "net_result", currency="MXN", period_type="annual")
    assert out["period"].is_unique and {"2024", "2025"} <= set(out["period"])
    assert set(out["unit"]) == {"millions"} and set(out["version"]) <= set(latest["version"])
    raw = latest[(latest["concept"] == "net_result") & (latest["currency"] == "MXN") & (latest["period_type"] == "annual")]
    assert dict(zip(out["period"], out["value"])) == dict(zip(raw["period"], raw["value"]))   # as printed


def test_real_bdi_series_is_one_row_per_year_and_keeps_the_partial_year_mark():
    text = (FIXTURES / "bdi" / "INDI01_annual_2019_2026.csv").read_text(encoding="utf-8")
    bdi = normalize_bdi(extract_bdi_table(text, "INDI01", "INDI01.csv"), {}, partial_year=2026)
    concept = sorted(set(bdi["concept"]))[0]
    out = pm.series(bdi, concept, from_year=2019)
    assert out["period"].is_unique and len(out) >= 2
    partial = bdi[(bdi["concept"] == concept) & (bdi["period"] == "2026")]
    if len(partial):
        assert list(out[out["period"] == "2026"]["page_or_table"]) == list(partial["page_or_table"])


def test_real_shcp_monthly_series_is_one_row_per_month_and_not_summed():
    cells = extract_shcp(FIXTURES / "shcp" / "ingreso_gasto_finan_extract.csv", ("XAB21",), 2019, None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        shcp = normalize_shcp(cells, {})
    concept = sorted(set(shcp["concept"]))[0]
    out = pm.series(shcp, concept)
    assert set(out["period_type"]) == {"month"} and out["period"].is_unique
    assert list(out["value"]) == list(shcp[shcp["concept"] == concept].sort_values("date")["value"])


def test_a_calculation_result_is_a_series_too(annexes_all):
    from pypemex import calculations as calc
    latest = annexes_all.drop_duplicates(["concept", "period", "period_type", "currency"], keep="last")
    result = calc.calculate(latest, ["net_margin"])
    out = pm.series(result, "calc_net_margin")
    assert out["period"].is_unique and set(out["formula_version"]) == {"1"} and out["derived"].all()


# ---- real annexes (network marker; the cache of the repository is used) ------------------------------------------

@pytest.mark.network
def test_one_call_on_the_real_annexes_returns_a_series_ready_to_plot(monkeypatch):
    monkeypatch.undo()                                                      # the autouse guard blocks sockets
    frame = pm.financials(sources=["pemex_annexes"], cache_dir=FIXTURES.parents[1] / ".cache")
    out = pm.series(frame, "net_result", currency="MXN", period_type="annual", from_year=2019, to_year=2025)
    assert list(out["period"]) == [str(y) for y in range(2019, 2026)] and out["period"].is_unique
    assert set(out["unit"]) == {"millions"} and (out["source"] != "").all() and (out["version"] != "").all()
    by_year = dict(zip(out["period"], out["value"]))
    assert by_year["2023"] == pytest.approx(8151.6567752751) and by_year["2024"] == pytest.approx(-780587.9607088021)
    both = pm.series(pm.financials(sources=["pemex_annexes"], version_policy="all", cache_dir=FIXTURES.parents[1] / ".cache"),
                     "distribution_costs", currency="MXN", period_type="annual", on_conflict="all")
    two = both[both["period"] == "2023"]
    assert len(two) >= 2 and two["value"].nunique() >= 2                  # 15,792.23 and 12,678.91: both, each with its annex
    with pytest.raises(ValueError, match="does not choose"):
        pm.series(pm.financials(sources=["pemex_annexes"], version_policy="all", cache_dir=FIXTURES.parents[1] / ".cache"),
                  "distribution_costs", currency="MXN", period_type="annual")
