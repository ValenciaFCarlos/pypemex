"""Page 1 of the replica web page (examples/replica_web): the data chain pypemex -> data.json -> page.

The offline tests need no browser and no network. The data test is marked ``network`` like the other tests that
read the real annexes: it runs with PYPEMEX_RUN_NETWORK=1 and uses the annexes cached in .cache (it downloads
them only if they are missing).
"""
import hashlib
import importlib.util
import json
import re
from importlib import metadata
from pathlib import Path

import pytest

from pypemex.schema import make_frame

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "examples" / "replica_web"
CHARTJS_SHA256 = "48444a82d4edcb5bec0f1965faacdde18d9c17db3063d042abada2f705c9f54a"  # chart.js 4.5.1, jsDelivr


DATA_MISSING = ("examples/replica_web/data.json and data.js are not in the repository (Pemex terms restrict republishing "
                "its figures); generate them with: python examples/replica_web/build_data.py (see docs/replica_web.md)")
HAVE_DATA = (WEB / "data.json").is_file() and (WEB / "data.js").is_file()
needs_data = pytest.mark.skipif(not HAVE_DATA, reason=DATA_MISSING)


def load_build_module():
    spec = importlib.util.spec_from_file_location("replica_build_data", WEB / "build_data.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- offline ---------------------------------------------------------------------------------------

def test_page_files_exist_and_chartjs_is_the_pinned_local_copy():
    for name in ("index.html", "style.css", "app.js", "build_data.py", "control_figures.json"):
        assert (WEB / name).is_file(), name
    chart = WEB / "vendor" / "chart.umd.min.js"
    assert hashlib.sha256(chart.read_bytes()).hexdigest() == CHARTJS_SHA256
    assert chart.read_text(encoding="utf-8").startswith("/*!\n * Chart.js v4.5.1")
    assert "MIT License" in (WEB / "vendor" / "LICENSE-chartjs.md").read_text(encoding="utf-8")


def test_the_page_makes_no_call_to_the_internet():
    external = re.compile(r"""(?:src|href)\s*=\s*["'](?:https?:)?//|fetch\(|XMLHttpRequest|WebSocket|@import|url\(\s*["']?https?:""")
    for name in ("index.html", "app.js", "style.css"):
        text = (WEB / name).read_text(encoding="utf-8")
        assert not external.search(text), name
    scripts = re.findall(r"""<script[^>]*src=["']([^"']+)["']""", (WEB / "index.html").read_text(encoding="utf-8"))
    assert scripts == ["vendor/chart.umd.min.js", "data.js", "app.js"]


@needs_data
def test_data_js_is_data_json_and_no_control_figure_disagrees():
    data = json.loads((WEB / "data.json").read_text(encoding="utf-8"))
    js = (WEB / "data.js").read_text(encoding="utf-8")
    assert js.startswith("window.PEMEX_DATA = ") and js.rstrip().endswith(";")
    assert json.loads(js[len("window.PEMEX_DATA = "):].rstrip().rstrip(";")) == data
    statuses = {row["status"] for row in data["control"]}
    assert statuses <= {"match", "no control", "not available"}, statuses   # never "mismatch"
    assert data["notice"]["unofficial"] and "PEMEX" in data["notice"]["attribution"]


def test_the_build_script_reads_nothing_but_pypemex():
    source = (WEB / "build_data.py").read_text(encoding="utf-8")
    for forbidden in ("read_csv", "read_excel", "pbi-proyectos", "pemex_financiero", ".csv", "PYPEMEX_EMAIL"):
        assert forbidden not in source, forbidden


def test_an_indicator_pypemex_does_not_deliver_is_shown_as_unavailable_with_its_reason():
    build = load_build_module()
    data = build.build(make_frame())
    for ind_id in ("I01", "I05", "I20", "I17", "I25", "I29a"):
        ind = data["indicators"][ind_id]
        assert ind["status"] == "unavailable" and ind["reason"], ind_id
        assert ind["series"] == {}
    assert data["indicators"]["I31"]["gap_status"] == "SIN EVIDENCIA"
    controls = json.loads((WEB / "control_figures.json").read_text(encoding="utf-8"))
    rows = build.apply_controls(data, controls)
    assert {r["status"] for r in rows} <= {"not available", "no control"}
    assert all(r["shown"] is None for r in rows)


def test_a_wrong_value_is_reported_as_a_mismatch():
    build = load_build_module()
    data = {"indicators": {"I01": {"name": "Revenue", "status": "available", "series": {"2025": 100.0}}}}
    controls = {"entries": [{"indicator": "I01", "period": "2025", "control": 101.0, "tolerance": 0.001}]}
    assert build.apply_controls(data, controls)[0]["status"] == "mismatch"
    controls["entries"][0]["control"] = 100.0005
    assert build.apply_controls(data, controls)[0]["status"] == "match"


# ---- real annexes (network marker; the cache of the repository is used) ------------------------------

@pytest.mark.network
def test_page_1_data_is_built_from_pypemex_and_every_control_figure_matches(tmp_path, monkeypatch):
    build = load_build_module()
    monkeypatch.delenv("PYPEMEX_NAME", raising=False)
    monkeypatch.delenv("PYPEMEX_EMAIL", raising=False)       # the page needs no SEC identity
    assert build.main(["--cache-dir", str(ROOT / ".cache"), "--out-dir", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "data.json").read_text(encoding="utf-8"))
    rows = {(r["indicator"], r["period"]): r for r in data["control"]}
    assert not [k for k, r in rows.items() if r["status"] == "mismatch"]
    matched = {k for k, r in rows.items() if r["status"] == "match"}
    assert matched == {("I01", "2025"), ("I05", "2025"), ("I04", "2025"), ("I10", "2025"), ("I17", "2025"),
                       ("I25", "2025"), ("I29a", "2019-2025"), ("I29b", "2019-2025"), ("I06", "2025"),
                       ("I07", "2025"), ("I23", "2024"), ("I23", "2025")}
    available = [i for i in data["indicators"].values() if i["status"] == "available"]
    assert len(available) == 23 and {i for i, v in data["indicators"].items() if v["status"] != "available"} == {
        "I31", "I30_labels"}
    if not HAVE_DATA:
        pytest.skip("the build works and the control figures match; the comparison with the committed data was skipped: " + DATA_MISSING)
    # the committed data.json is what the build produces now. F27: the list of documents is every annex that has a row of
    # a mapped concept in 2019-2025, and the new concepts (every row of the tables) bring two more unaudited annexes into
    # it; the figures, the sources and every indicator are unchanged, and data.json is not regenerated (examples/replica_web
    # is left as it is until the page is finished).
    committed = json.loads((WEB / "data.json").read_text(encoding="utf-8"))
    committed_documents, built_documents = committed.pop("annex_documents"), data.pop("annex_documents")
    # F30: the 2010-2013 workbooks keep the currency of their columns, so the documents an indicator lists as inputs include
    # them; the figures and the sources are unchanged (only the lists of documents may grow).
    def strip(node, lists):
        if isinstance(node, dict):
            if isinstance(node.get("documents"), list):
                lists.append(set(node.pop("documents")))
            for value in node.values():
                strip(value, lists)
        elif isinstance(node, list):
            for value in node:
                strip(value, lists)

    committed_lists, built_lists = [], []
    strip(committed, committed_lists)
    strip(data, built_lists)
    # F34: the committed data.json carries the library version of the day it was built; the version moves with each release
    # and the page is left as it is, so the version is checked as a field of its own, not compared with the figures.
    assert committed.pop("pypemex_version") and data.pop("pypemex_version") == metadata.version("pypemex")
    assert committed == data and len(committed_lists) == len(built_lists)
    assert all(c <= b for c, b in zip(committed_lists, built_lists)) and set(committed_documents) <= set(built_documents)
