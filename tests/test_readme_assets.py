"""The pictures and links of the README: well-formed, self-contained, honest. Offline, no data needed.

The six SVG files of ``assets/`` are shown by GitHub through ``<img>``; they must work alone (no script, no external font or
image), say what they show (``<title>``, ``<desc>``) and, for the generated ones (``stats``, ``glance``, ``data-flow``, ``terminal``),
agree with ``docs/catalog_snapshot.json`` and ``docs/terminal_capture.json``.
"""
import importlib.util
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
README = ROOT / "README.md"
SVG_NS = "{http://www.w3.org/2000/svg}"
EXPECTED_SVGS = {"banner.svg", "before-after.svg", "data-flow.svg", "glance.svg", "stats.svg", "terminal.svg"}
F47_SVGS = ("terminal.svg", "glance.svg", "data-flow.svg")
MAX_F47_BYTES = 60 * 1024
MAX_SVG_BYTES = 100 * 1024
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PERSONAL_PATH = re.compile(r"[A-Za-z]:\\Users\\|/Users/|/home/|\\\\Users\\\\", re.I)


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_catalog = _load("build_catalog")
build_assets = _load("build_assets")
SVG_FILES = sorted(ASSETS.glob("*.svg"))


@pytest.fixture(scope="module")
def snapshot():
    return json.loads((ROOT / "docs" / "catalog_snapshot.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def readme():
    return README.read_text(encoding="utf-8")


def test_the_six_svg_files_exist():
    assert {p.name for p in SVG_FILES} == EXPECTED_SVGS, f"assets/ holds {sorted(p.name for p in SVG_FILES)}, expected {sorted(EXPECTED_SVGS)}"


@pytest.mark.parametrize("path", SVG_FILES, ids=lambda p: p.name)
def test_svg_is_well_formed_xml_with_svg_root(path):
    root = ET.fromstring(path.read_bytes())
    assert root.tag == f"{SVG_NS}svg", f"{path.name}: the root element is {root.tag}"
    assert root.get("viewBox"), f"{path.name}: no viewBox, it would not scale"


@pytest.mark.parametrize("path", SVG_FILES, ids=lambda p: p.name)
def test_svg_is_self_contained(path):
    text = path.read_text(encoding="utf-8")
    root = ET.fromstring(text)
    tags = {el.tag.replace(SVG_NS, "") for el in root.iter()}
    for forbidden in ("script", "image", "foreignObject", "a", "use", "style"):
        assert forbidden not in tags, f"{path.name}: <{forbidden}> is not allowed (the picture must be self-contained)"
    for el in root.iter():
        for attribute, value in el.attrib.items():
            name = attribute.split("}")[-1]
            assert not name.startswith("on"), f"{path.name}: event attribute {name}"
            if name == "href":
                assert value.startswith("#"), f"{path.name}: external href {value!r}"
    assert not re.search(r"@import|@font-face|url\(\s*['\"]?(?:https?:|//|data:|file:)", text, re.I), f"{path.name}: external resource"
    assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", _without_install_line(text)), f"{path.name}: a web address inside the picture"
    for family in re.findall(r'font-family="([^"]+)"', text):
        assert "sans-serif" in family or "monospace" in family, f"{path.name}: font-family {family!r} has no generic fallback"


@pytest.mark.parametrize("path", SVG_FILES, ids=lambda p: p.name)
def test_svg_has_title_desc_dark_background_and_is_small(path):
    root = ET.fromstring(path.read_bytes())
    title, desc = root.find(f"{SVG_NS}title"), root.find(f"{SVG_NS}desc")
    assert title is not None and (title.text or "").strip(), f"{path.name}: no <title>"
    assert desc is not None and len((desc.text or "").strip()) > 20, f"{path.name}: no <desc>"
    first = next(el for el in root if el.tag not in (f"{SVG_NS}title", f"{SVG_NS}desc", f"{SVG_NS}defs"))
    assert first.tag == f"{SVG_NS}rect" and first.get("fill", "").startswith(("#0", "#1", "url(")), (
        f"{path.name}: the first drawn element must be the dark background rect, so the picture reads the same on a light or dark page")
    assert path.stat().st_size < MAX_SVG_BYTES, f"{path.name} is {path.stat().st_size:,} bytes, the limit is {MAX_SVG_BYTES:,}"
    assert not (EMAIL.findall(path.read_text(encoding="utf-8")) or PERSONAL_PATH.findall(path.read_text(encoding="utf-8")))


def _without_install_line(text: str) -> str:
    """The terminal window prints the install command as visible text; that one address is the only one allowed (never in an attribute)."""
    return text.replace("git+https://github.com/ValenciaFCarlos/pypemex", "")


def _texts(path: Path) -> list[str]:
    return ["".join(el.itertext()).strip() for el in ET.fromstring(path.read_bytes()).iter(f"{SVG_NS}text")]


def test_stats_svg_figures_match_the_snapshot(snapshot):
    texts = _texts(ASSETS / "stats.svg")
    series = sum(s["series"] for s in snapshot["sources"].values())
    points = sum(s["data_points"] for s in snapshot["sources"].values())
    assert f"{series:,}" in texts, f"stats.svg does not show {series:,} series; regenerate with: {build_assets.REGENERATE}"
    assert f"{points:,}" in texts, f"stats.svg does not show {points:,} data points; regenerate with: {build_assets.REGENERATE}"
    assert str(len(snapshot["sources"])) in texts
    assert snapshot["snapshot_date"] in texts
    for key, source in snapshot["sources"].items():
        assert source["name"] in texts, f"stats.svg has no row for {source['name']}"
        assert build_assets.cross_checked_share(source["controls"]) in texts, f"{key}: cross-checked share missing from stats.svg"
        assert sum(source["controls"].values()) == source["data_points"]
    assert snapshot["sources"]["pemex_bdi"]["controls"]["weak"] > 0
    assert "Same-source consistency only (weak)" in texts, "the legend must say that weak is not a strong check"
    for control, label in build_catalog.CONTROL_LABEL.items():
        assert f"{label} ({build_catalog.CONTROL_ID[control]})" in texts, f"stats.svg legend lacks {label!r} with its identifier"
    assert "cross-checked" in texts and not any(t == "verified" for t in texts)


def test_stats_svg_is_what_the_tool_generates(snapshot):
    on_disk = (ASSETS / "stats.svg").read_text(encoding="utf-8")
    assert on_disk == build_assets.render_stats(snapshot), f"assets/stats.svg is out of date; regenerate with: {build_assets.REGENERATE}"


def test_verification_table_is_what_the_tool_generates(snapshot, readme):
    start, end = build_assets.START, build_assets.END
    assert start in readme and end in readme, "README.md lost its AUTO:verification markers"
    on_disk = readme[readme.index(start): readme.index(end) + len(end)]
    assert on_disk == build_assets.render_verification(snapshot), f"the verification table is out of date; regenerate with: {build_assets.REGENERATE}"


def test_catalog_auto_block_is_untouched(snapshot, readme):
    block = readme[readme.index(build_catalog.START): readme.index(build_catalog.END) + len(build_catalog.END)]
    highlights = json.loads((ROOT / "docs" / "catalog_highlights.json").read_text(encoding="utf-8"))
    assert block == build_catalog.render_block(snapshot, highlights), "the AUTO:catalog block is not what build_catalog.py generates"


def _slug(heading: str) -> str:
    return build_catalog.anchor(re.sub(r"[*`_]", "", heading).strip())


def _local_targets(readme: str):
    """Relative files and in-page anchors the README points to, from markdown and from HTML."""
    code = re.sub(r"```.*?```", "", readme, flags=re.S)
    raw = re.findall(r"!?\[[^\]]*\]\(([^)\s]+)\)", code) + re.findall(r'(?:src|href)="([^"]+)"', code)
    return [t for t in raw if not re.match(r"[a-z][a-z0-9+.-]*:", t)]


def test_every_relative_link_and_image_of_the_readme_exists(readme):
    targets = _local_targets(readme)
    assert any(t.startswith("assets/") for t in targets), "the README shows no picture of assets/"
    headings = {_slug(h) for h in re.findall(r"^#{1,6}\s+(.+)$", readme, flags=re.M)}
    for target in targets:
        path, _, fragment = target.partition("#")
        if path:
            assert (ROOT / path).exists(), f"README.md points to {path!r}, which does not exist"
        elif fragment:
            assert fragment in headings, f"README.md links to #{fragment}, which is no heading"


def test_every_image_of_the_readme_has_alternative_text(readme):
    markdown = re.findall(r"!\[([^\]]*)\]\(([^)\s]+)\)", readme)
    html = [(alt, src) for src, alt in re.findall(r'<img[^>]*?src="([^"]+)"[^>]*?alt="([^"]*)"', readme)]
    images = markdown + html
    shown = {Path(src).name for _, src in images if src.startswith("assets/")}
    assert shown == (EXPECTED_SVGS - {"banner.svg"}) | {"banner_up.jpeg", "banner_down.jpeg"}, \
        "the README shows five SVG pictures (banner.svg is kept but no longer used) and the two banners"
    for alt, src in images:
        needed = 20 if src.startswith("assets/") else 1     # a badge needs a name, a picture needs a description
        assert len(alt.strip()) >= needed, f"image {src} has no descriptive alternative text"


def test_readme_sections_come_in_the_planned_order(readme):
    wanted = ["Why pypemex?", "What you get", "How it works", "Calculations", "What you can do", "Get started", "How it is verified",
              "Known limitations", "Authorship and AI assistance", "Legal notice and data licenses", "Documentation"]
    headings = re.findall(r"^##\s+(.+)$", readme, flags=re.M)
    positions = [headings.index(w) for w in wanted]
    assert positions == sorted(positions), f"README sections out of order: {[headings[i] for i in sorted(positions)]}"


def test_readme_install_does_not_pretend_to_be_on_pypi(readme):
    fenced = "\n".join(re.findall(r"```bash\n(.*?)```", readme, flags=re.S))
    assert "pip install git+https://github.com/ValenciaFCarlos/pypemex" in fenced
    assert not re.search(r"^pip install pypemex\s*$", fenced, flags=re.M), "the README tells users to install from PyPI, where it is not published"
    assert "pypi.org" not in readme.lower() and "img.shields.io/pypi" not in readme, "a PyPI link or badge before the release"


def test_readme_gives_the_shcp_split_and_does_not_overstate_its_controls(readme, snapshot):
    shcp = [s for s in snapshot["series"] if s["source"] == "shcp"]
    sector_wide = [s for s in shcp if "Pemex" not in s["label"] and not s["concept"].split("|")[1].startswith("XKC")]
    assert (len(shcp), len(shcp) - len(sector_wide), len(sector_wide)) == (41, 36, 5)
    assert "41 SHCP series (36 of the Pemex unit plus 5 sector-wide)" in readme
    assert "Only six Pemex series" not in readme, "five of the six SHCP series with a published-figure test are sector-wide, not Pemex"


def test_readme_has_no_emails_or_personal_paths(readme):
    assert not EMAIL.findall(readme), f"an email address in README.md: {EMAIL.findall(readme)[:3]}"
    assert not PERSONAL_PATH.findall(readme), "a personal path in README.md"


@pytest.mark.parametrize("name", F47_SVGS)
def test_f47_svg_is_small_clean_and_has_no_external_reference(name):
    path = ASSETS / name
    text = path.read_text(encoding="utf-8")
    ET.fromstring(text)                                                     # well-formed XML
    assert path.stat().st_size < MAX_F47_BYTES, f"{name} is {path.stat().st_size:,} bytes, the limit is {MAX_F47_BYTES:,}"
    assert "<script" not in text.lower()
    for el in ET.fromstring(text).iter():
        for attribute, value in el.attrib.items():
            if attribute.split("}")[-1] in ("href", "src"):
                assert value.startswith("#"), f"{name}: external {attribute} {value!r}"
    assert not re.search(r"https?://(?!www\.w3\.org/2000/svg)", _without_install_line(text)), f"{name}: a web address inside the picture"
    assert not EMAIL.findall(text) and not PERSONAL_PATH.findall(text)
    sizes = [float(m) for m in re.findall(r'font-size="([\d.]+)"', text)]
    assert sizes and min(sizes) >= 11, f"{name}: text smaller than 11 px"


def test_glance_svg_figures_match_the_snapshot_and_the_formulas(snapshot):
    texts = _texts(ASSETS / "glance.svg")
    series = sum(s["series"] for s in snapshot["sources"].values())
    points = sum(s["data_points"] for s in snapshot["sources"].values())
    formulas = len(_load_calculations().list_formulas())
    assert snapshot["formulas"] == formulas, "docs/catalog_snapshot.json is out of date: the formulas of the code differ"
    for figure in (str(len(snapshot["sources"])), f"{series:,}", f"{points:,}", str(formulas)):
        assert figure in texts, f"glance.svg does not show {figure}; regenerate with: {build_assets.REGENERATE}"
    assert (len(snapshot["sources"]), series, points, formulas) == (5, 5324, 119199, 71)


def test_data_flow_svg_shows_the_five_sources_the_layers_and_the_formula_count(snapshot):
    texts = " | ".join(_texts(ASSETS / "data-flow.svg"))
    for word in ("SEC EDGAR", "Quarterly annexes", "Annual audited PDFs", "BDI", "SHCP", "sec.gov/edgar", "ebdi.pemex.com", "hacienda.gob.mx",
                 "raw", "normalized", "homologated", "cell_id", "pypemex tables", "pypemex.calculations", "the core never imports it",
                 "Cached locally", "Every row keeps its source"):
        assert word in texts, f"data-flow.svg lacks {word!r}"
    assert f"{snapshot['formulas']} formulas" in texts


def test_terminal_svg_shows_the_literal_capture_and_no_value_rows(snapshot):
    capture = json.loads((ROOT / "docs" / "terminal_capture.json").read_text(encoding="utf-8"))
    texts = _texts(ASSETS / "terminal.svg")
    assert capture["cache_dir"] == ".cache_f47"
    for row in capture["coverage_output"].split(chr(10)):
        assert row.strip() in texts, f"terminal.svg does not show the captured output line {row!r}"
    assert any(t.startswith("['date', 'period'") and t.endswith("...]") for t in texts)
    assert capture["columns"][:3] == ["date", "period", "period_type"] and len(capture["columns"]) == 14
    first = capture["coverage_output"].split(chr(10))[1].split()          # the whole-source row: a count of cells, not a financial figure
    assert int(first[3]) == snapshot["sources"]["pemex_annexes"]["data_points"], "homologated cells of the capture differ from the snapshot"
    assert "Unofficial · not affiliated with Pemex · MIT" in texts
    assert not any("latest data" in t.lower() or "pypi.org" in t.lower() for t in texts)
    assert "$ pip install git+https://github.com/ValenciaFCarlos/pypemex" in texts


def test_generated_svgs_are_what_the_tool_generates(snapshot):
    for path, svg in build_assets.generated(snapshot).items():
        assert path.read_text(encoding="utf-8") == svg, f"assets/{path.name} is out of date; regenerate with: {build_assets.REGENERATE}"


def _load_calculations():
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from pypemex import calculations
    return calculations


def test_readme_shows_terminal_and_glance_after_the_status_and_before_why(readme):
    order = [readme.index(m) for m in ("**Status: 0.1.0", "assets/terminal.svg", "assets/glance.svg", "## Why pypemex?")]
    assert order == sorted(order), "README: Status, then terminal.svg, then glance.svg, then Why pypemex?"
    assert readme.count("assets/terminal.svg") == readme.count("assets/glance.svg") == readme.count("assets/data-flow.svg") == 1
    assert readme.index("assets/data-flow.svg") > readme.index("## How it works")


BANNERS = ("banner_up.jpeg", "banner_down.jpeg", "banner_catalogo.png")
MAX_BANNER_BYTES = 600 * 1024


@pytest.mark.parametrize("name", BANNERS)
def test_banner_exists_and_is_light(name):
    path = ASSETS / name
    assert path.is_file(), f"assets/{name} is missing"
    assert path.stat().st_size < MAX_BANNER_BYTES, f"assets/{name} weighs {path.stat().st_size} bytes (limit {MAX_BANNER_BYTES})"


@pytest.mark.parametrize("name", BANNERS[:2])
def test_readme_references_banners(name):
    assert f"assets/{name}" in README.read_text(encoding="utf-8")


def test_banner_up_is_first_and_banner_down_is_before_documentation():
    text = README.read_text(encoding="utf-8")
    assert text.lstrip().startswith('<p align="center"><img src="assets/banner_up.jpeg"')
    assert "assets/banner.svg" not in text
    assert text.index("assets/banner_down.jpeg") < text.index("## Documentation")


def test_catalog_index_starts_with_catalog_banner():
    index = (ROOT / "docs" / "catalog.md").read_text(encoding="utf-8")
    assert index.lstrip().startswith('<p align="center"><img src="../assets/banner_catalogo.png"')
