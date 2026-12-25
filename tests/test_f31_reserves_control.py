"""F31: the published reserve totals of Pemex (fixed values, with their source) control the BDI columns.
Offline: the published figures and the control rule. With PYPEMEX_RUN_NETWORK=1 the control reads the repository cache (``.cache``).
The PDF files are not needed: the figures were read once (2026-12-25) and are cited in docs/control_figures.md."""
import os

import pandas as pd
import pytest

from pypemex.validate import reserves_published as rp

NETWORK = os.environ.get("PYPEMEX_RUN_NETWORK") == "1"


def test_each_year_of_the_published_figures_closes_its_own_sum():
    """Probadas + probables + posibles = total in every published year (to the rounding of three one-decimal figures)."""
    for year in range(2015, 2021):
        parts = sum(rp.OFFICIAL[(cat, year)][0] for cat in ("probadas", "probables", "posibles"))
        assert abs(parts - rp.OFFICIAL[("total", year)][0]) <= 0.2, year


def test_the_2020_figures_printed_in_the_publication():
    assert rp.OFFICIAL[("total", 2020)][0] == 17962.0 and rp.OFFICIAL[("probables", 2020)][0] == 6143.3
    assert rp.PEMEX_OWN_2020["total"] == 19534.9 and rp.PEMEX_OWN_2020["probables"] == 6395.6


def test_national_figures_are_kept_apart_from_the_pemex_columns():
    assert rp.NATIONAL[2021]["3P"] == 22847.0 and rp.NATIONAL[2023]["3P"] == 23080.8
    assert all(year not in (2021, 2023) for (_, year) in rp.OFFICIAL)


def _frame(values):
    rows = [(c, f"{year}-01-01", v) for c in rp.CONCEPTS["total"][:1] for year, v in values.items()]
    return pd.DataFrame(rows, columns=["concept", "period", "value"])


def test_control_needs_matching_years_and_no_difference():
    good = {y: rp.OFFICIAL[("total", y)][0] for y in range(2015, 2021)}
    assert rp.control(_frame(good)).query("category == 'total'").iloc[0]["status"] == "verified_official"
    bad = {**good, 2018: good[2018] + 5}
    line = rp.control(_frame(bad)).query("category == 'total'").iloc[0]
    assert line["status"] == "weak" and line["differing"] == "2018"
    few = {y: good[y] for y in (2015, 2016)}
    assert rp.control(_frame(few)).query("category == 'total'").iloc[0]["status"] == "weak"


@pytest.mark.skipif(not NETWORK, reason="reads the repository cache (PYPEMEX_RUN_NETWORK=1)")
def test_the_bdi_columns_equal_the_published_figures_2015_2020_and_stay_below_the_national_ones():
    import warnings
    from pypemex.api import _control_inputs
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mapped = _control_inputs(".cache", False, False)[3]
    lines = rp.control(mapped)
    assert len(lines) == 12 and set(lines["status"]) == {"verified_official"}, lines
    by_concept = {c: {int(str(p)[:4]): float(v) for p, v in zip(f["period"], f["value"])} for c, f in mapped.groupby("concept")}
    for year, national in rp.NATIONAL.items():
        assert by_concept["bdi|HCSRSV|probadas|total_mmbpce"][year] < national["1P"]
        assert by_concept["bdi|HCSRSV|total|total_mmbpce"][year] < national["3P"]
