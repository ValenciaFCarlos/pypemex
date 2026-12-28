"""docs/calculations.md is generated from the code by tools/build_calculations_doc.py; these tests keep it honest. Offline, no data."""
import importlib.util
import re
from pathlib import Path

from pypemex import calculations as calc

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_calculations_doc", ROOT / "tools" / "build_calculations_doc.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
DOC = ROOT / "docs" / "calculations.md"


def test_calculations_doc_is_what_the_tool_generates():
    assert DOC.exists(), f"docs/calculations.md is missing. Regenerate with: {tool.REGENERATE}"
    assert DOC.read_text(encoding="utf-8") == tool.render(), f"docs/calculations.md is out of date. Regenerate with: {tool.REGENERATE}"
    assert tool.main(["check"]) == 0


def test_calculations_doc_counts_the_same_formulas_as_the_code():
    names = list(calc.list_formulas()["name"])
    rows = re.findall(r"^\| `([^`]+)` \|", DOC.read_text(encoding="utf-8"), flags=re.M)
    assert rows == names, "the rows of docs/calculations.md are not the registered formulas, in order"
    assert len(rows) == len(set(rows)) == 71, f"expected 71 formulas, the code has {len(names)}"
    assert f"The {len(names)} formulas" in DOC.read_text(encoding="utf-8")


def test_every_row_has_a_test_column_and_only_cuenta_publica_counts_as_published():
    text = DOC.read_text(encoding="utf-8")
    for line in (l for l in text.splitlines() if re.match(r"\| `", l)):
        last = line.rstrip(" |").rsplit("|", 1)[1].strip()
        assert last.startswith(tool.NO_TEST) or last.startswith("tested against the published"), line[:80]
    for name in calc.list_formulas()["name"]:
        f = calc.formula(name)
        tested = tool.test_text(f.control).startswith("tested against")
        assert tested == ("Cuenta Publica" in f.control), name


def test_calculations_doc_copies_no_figures_and_no_personal_data():
    text = DOC.read_text(encoding="utf-8")
    assert not re.search(r"\d{1,3},\d{3}", text), "a thousands-grouped figure in docs/calculations.md: the figures stay in the tests"
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text) and not re.search(r"[A-Za-z]:[\\/]Users[\\/]|/home/", text)
    assert "not official Pemex metrics" in text
