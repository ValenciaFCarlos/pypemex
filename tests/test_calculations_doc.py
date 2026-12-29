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


def FORMULA_TABLES() -> str:
    """The part of the doc with the formula tables (before the table of assumptions of the added formulas)."""
    text = DOC.read_text(encoding="utf-8")
    return text[:text.index("## Names that are easy to confuse")]


def test_calculations_doc_counts_the_same_formulas_as_the_code():
    names = list(calc.list_formulas()["name"])
    rows = re.findall(r"^\| `([^`]+)` \|", FORMULA_TABLES(), flags=re.M)
    assert sorted(rows) == sorted(names), "the rows of docs/calculations.md are not the registered formulas"
    assert rows == [n for _, group in tool.grouped(names) for n in group], "the rows are not in the order of the methodology groups"
    assert len(rows) == len(set(rows)) == 81, f"expected 81 formulas, the code has {len(names)}"
    assert f"The {len(names)} formulas" in DOC.read_text(encoding="utf-8")


def test_every_row_has_a_test_column_and_only_cuenta_publica_counts_as_published():
    text = FORMULA_TABLES()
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


README = ROOT / "README.md"


def readme_section() -> str:
    readme = README.read_text(encoding="utf-8")
    start = readme.index("\n## Calculations\n")
    return readme[start + 1:readme.index("\n## ", start + 1)]


def test_readme_calculations_is_short_with_the_highlighted_table_and_the_link():
    section = readme_section()
    assert "```" not in section, "no code example in the README Calculations section"
    assert "(docs/calculations.md)" in section
    assert tool.START in section and tool.END in section
    rows = re.findall(r"^\| `([^`]+)` \|", section, flags=re.M)
    assert rows == list(tool.HIGHLIGHTED) and len(rows) == 5
    assert len(section.splitlines()) < 25
    for header in ("Formula", "What it measures", "Formula text", "Tested against a published figure"):
        assert header in section


def test_readme_formula_table_is_what_the_tool_generates_from_the_code():
    readme = README.read_text(encoding="utf-8")
    assert tool.render_readme(readme) == readme, f"the README formula table is out of date. Regenerate with: {tool.REGENERATE}"


def test_the_five_highlighted_formulas_exist_and_their_text_is_the_code_definition():
    names = set(calc.list_formulas()["name"])
    section = readme_section()
    for name in tool.HIGHLIGHTED:
        assert name in names
        assert f"`{calc.formula(name).definition}`" in section, name


def test_every_formula_is_in_exactly_one_topic_group():
    listed = [n for group in tool.GROUPS.values() for n in group]
    assert sorted(listed) == sorted(calc.list_formulas()["name"]) and len(listed) == len(set(listed)) == 81


def test_calculations_doc_starts_with_the_moved_explanation():
    text = DOC.read_text(encoding="utf-8")
    for needle in ("The core extracts; it never calculates", "What the included formulas are", "Use an included formula",
                   "Write your own", "Changing an included formula is a new version", "Who defines the formulas"):
        assert needle in text, needle
    assert text.index("Write your own") < text.index("### Standard ratio")
    assert "formula_hashes.json" in text and "calculate_with" in text


def test_no_relative_link_of_the_readme_or_the_docs_points_to_a_missing_file():
    pattern = re.compile(r"\]\(([^)\s]+)\)|(?:src|href)=\"([^\"]+)\"")
    files = [README, *sorted((ROOT / "docs").rglob("*.md"))]
    missing = []
    for path in files:
        for m in pattern.finditer(path.read_text(encoding="utf-8")):
            target = m.group(1) or m.group(2)
            if re.match(r"([a-z]+:|#|mailto:)", target):
                continue
            file_part = target.split("#", 1)[0]
            if file_part and not (path.parent / file_part).exists():
                missing.append(f"{path.relative_to(ROOT)} -> {target}")
    assert not missing, missing


def test_every_formula_states_origin_and_methodology_and_the_doc_groups_by_methodology():
    from pypemex.calculations.engine import METHODOLOGIES, ORIGINS
    listing = calc.list_formulas()
    assert {"origin", "methodology"} <= set(listing.columns)
    assert set(listing["methodology"]) <= set(METHODOLOGIES) and set(listing["origin"]) <= set(ORIGINS)
    assert not (listing["methodology"] == "").any() and not (listing["origin"] == "").any()
    text = DOC.read_text(encoding="utf-8")
    for methodology in METHODOLOGIES:
        assert f"### {methodology[0].upper() + methodology[1:]} (" in text
    for name in listing["name"]:
        f = calc.formula(name)
        assert (f.origin, f.methodology) == (listing.set_index("name").loc[name, "origin"], listing.set_index("name").loc[name, "methodology"])


def test_the_readme_calculations_section_carries_the_exact_statement():
    statement = ("Every formula in pypemex.calculations states its definition, the type of method it uses (standard ratio, author's own "
                 "definition, published figure, or simple sum), its assumptions and whether it has been tested against a published "
                 "figure. Standard ratios use common definitions from financial analysis; formulas specific to Pemex are marked as "
                 "the author's own definition. pypemex is not endorsed by any professional body.")
    assert statement in readme_section()
    assert "CFA" not in README.read_text(encoding="utf-8")


def test_confusable_names_are_explained_in_the_doc_without_renaming_any_formula():
    text = DOC.read_text(encoding="utf-8")
    assert "## Names that are easy to confuse" in text
    listed = {n for names, _, _ in tool.NAME_WARNINGS for n in names.split(", ")}
    assert listed <= set(calc.list_formulas()["name"]), "a warning names a formula that does not exist"
    for name in ("net_debt", "net_principal_repaid", "gross_debt_to_ebitda", "ebitda_to_finance_cost", "operating_plus_investing_cf",
                 "implied_reserve_change_ratio"):
        assert name in listed
    assert len(calc.list_formulas()) == 81
