"""The README figures, docs/catalog.md and docs/catalog/ are generated from docs/catalog_snapshot.json; these tests keep them honest.

Offline, no data needed. When one fails, the message says which command regenerates what.
"""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "build_catalog.py"

spec = importlib.util.spec_from_file_location("build_catalog", TOOL)
build_catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_catalog)

RENDER = build_catalog.REGENERATE
SNAPSHOT_CMD = build_catalog.REGENERATE_SNAPSHOT
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PERSONAL_PATH = re.compile(r"[A-Za-z]:\\Users\\|/Users/|/home/|\\\\Users\\\\", re.I)


@pytest.fixture(scope="module")
def snapshot():
    return json.loads((ROOT / "docs" / "catalog_snapshot.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def highlights():
    return json.loads((ROOT / "docs" / "catalog_highlights.json").read_text(encoding="utf-8"))


def first_difference(expected: str, actual: str) -> str:
    for number, (a, b) in enumerate(zip(expected.splitlines(), actual.splitlines()), start=1):
        if a != b:
            return f"first difference at line {number}:\n  generated: {a[:200]}\n  on disk:   {b[:200]}"
    return f"the length differs ({len(expected.splitlines())} generated lines, {len(actual.splitlines())} on disk)"


def test_readme_auto_block_is_what_the_tool_generates(snapshot, highlights):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert build_catalog.START in readme and build_catalog.END in readme, "README.md lost its AUTO:catalog markers"
    on_disk = readme[readme.index(build_catalog.START): readme.index(build_catalog.END) + len(build_catalog.END)]
    expected = build_catalog.render_block(snapshot, highlights)
    assert on_disk == expected, (
        f"the AUTO block of README.md is not what tools/build_catalog.py generates ({first_difference(expected, on_disk)}). "
        f"Do not edit it by hand; regenerate with: {RENDER}")


def test_catalog_files_are_what_the_tool_generates(snapshot):
    for path, expected in build_catalog.catalog_files(snapshot).items():
        name = path.relative_to(ROOT).as_posix()
        assert path.exists(), f"{name} is missing. Regenerate with: {RENDER}"
        on_disk = path.read_text(encoding="utf-8")
        assert on_disk == expected, (
            f"{name} is not what tools/build_catalog.py generates ({first_difference(expected, on_disk)}). "
            f"Regenerate with: {RENDER}")


def test_catalog_folder_has_no_stale_pages(snapshot):
    expected = {p.name for p in build_catalog.catalog_files(snapshot) if p.parent == build_catalog.CATALOG_DIR}
    found = {p.name for p in build_catalog.CATALOG_DIR.glob("*") if p.is_file()}
    assert found == expected, f"docs/catalog/ differs from what the tool generates (extra: {sorted(found - expected)}, "                              f"missing: {sorted(expected - found)}). Regenerate with: {RENDER}"


def test_every_catalog_file_is_small_enough_for_github(snapshot):
    for path in build_catalog.catalog_files(snapshot):
        size = path.stat().st_size
        assert size < build_catalog.MAX_PAGE_BYTES, (
            f"{path.relative_to(ROOT).as_posix()} is {size:,} bytes; GitHub stops rendering large markdown files. "
            f"Split the topic by source in tools/build_catalog.py (limit {build_catalog.MAX_PAGE_BYTES:,} bytes)")


def test_every_topic_with_series_has_a_page_linked_from_the_index(snapshot):
    index = (ROOT / "docs" / "catalog.md").read_text(encoding="utf-8")
    for topic in build_catalog.TOPIC_ORDER:
        if build_catalog.topic_series(snapshot, topic):
            page = build_catalog.topic_page(topic)
            assert (ROOT / page).exists(), f"no page {page} for topic {topic}"
            assert f"(catalog/{build_catalog.topic_slug(topic)}.md)" in index, f"docs/catalog.md does not link {page}"


def test_snapshot_holds_only_metadata_and_no_figures(snapshot):
    assert set(snapshot) == set(build_catalog.TOP_FIELDS), (
        f"unexpected top-level fields {sorted(set(snapshot) ^ set(build_catalog.TOP_FIELDS))}; "
        f"the snapshot is metadata and counts only. Regenerate with: {SNAPSHOT_CMD}")
    for key, source in snapshot["sources"].items():
        assert set(source) == set(build_catalog.SOURCE_FIELDS), f"source {key}: unexpected fields {sorted(set(source) ^ set(build_catalog.SOURCE_FIELDS))}"
        assert set(source["controls"]) == set(build_catalog.CONTROLS)
    assert snapshot["series"], "the snapshot has no series"
    for s in snapshot["series"]:
        assert set(s) == set(build_catalog.SERIES_FIELDS), f"series {s.get('concept')}: unexpected fields {sorted(set(s) ^ set(build_catalog.SERIES_FIELDS))}"
        assert s["source"] in build_catalog.SOURCES
        assert s["control"] in build_catalog.CONTROLS, f"series {s['concept']}: unknown control {s['control']!r}"
        assert s["topic"] in build_catalog.TOPIC_NAME, f"series {s['concept']}: unknown topic {s['topic']!r}"
        assert isinstance(s["points"], int) and s["points"] > 0
        for field in ("first_year", "last_year"):
            assert s[field] is None or (isinstance(s[field], int) and 1900 <= s[field] <= 2100)
        assert isinstance(s["period_types"], list)


def test_snapshot_has_no_float_values_emails_or_personal_paths():
    text = (ROOT / "docs" / "catalog_snapshot.json").read_text(encoding="utf-8")

    def floats(node, found):
        if isinstance(node, float):
            found.append(node)
        elif isinstance(node, dict):
            for value in node.values():
                floats(value, found)
        elif isinstance(node, list):
            for value in node:
                floats(value, found)
        return found

    assert not floats(json.loads(text), []), "the snapshot holds a decimal number: it must hold counts, years and names only"
    assert not EMAIL.findall(text), f"an email address in docs/catalog_snapshot.json: {EMAIL.findall(text)[:3]}"
    assert not PERSONAL_PATH.findall(text), "a personal path in docs/catalog_snapshot.json"
    others = [ROOT / "docs" / "catalog_highlights.json", ROOT / "docs" / "catalog.md", *sorted((ROOT / "docs" / "catalog").glob("*.md"))]
    for path in others:
        other = path.read_text(encoding="utf-8")
        name = path.relative_to(ROOT).as_posix()
        assert not EMAIL.findall(other), f"an email address in {name}"
        assert not PERSONAL_PATH.findall(other), f"a personal path in {name}"


def test_snapshot_counts_add_up(snapshot):
    for key, source in snapshot["sources"].items():
        mine = [s for s in snapshot["series"] if s["source"] == key]
        assert source["series"] == len(mine), f"{key}: series count differs from the rows. Regenerate with: {SNAPSHOT_CMD}"
        assert source["data_points"] == sum(s["points"] for s in mine)
        assert sum(source["controls"].values()) == source["data_points"], f"{key}: the control split does not add up to the data points"


def test_every_highlight_label_matches_at_least_one_real_series(snapshot, highlights):
    assert highlights["groups"], "docs/catalog_highlights.json has no groups"
    labels = [g["label"] for g in highlights["groups"]]
    assert len(labels) == len(set(labels)), f"duplicate highlight labels: {[l for l in labels if labels.count(l) > 1]}"
    empty = [g["label"] for g in highlights["groups"] if not build_catalog.group_series(snapshot, g)]
    assert not empty, (f"highlight label(s) matching no series of the snapshot: {empty}. Fix docs/catalog_highlights.json "
                       f"(or refresh the snapshot with: {SNAPSHOT_CMD}), then run: {RENDER}")


def test_every_highlight_names_a_known_topic(highlights):
    unknown = [g["label"] for g in highlights["groups"] if g["topic"] not in build_catalog.TOPIC_NAME]
    assert not unknown, f"highlight group(s) with an unknown topic: {unknown}"


def test_the_tool_check_mode_agrees_with_the_tests(capsys):
    assert build_catalog.main(["check"]) == 0, f"README.md or the catalog (docs/catalog.md, docs/catalog/) out of date; regenerate with: {RENDER}"


def test_cross_checked_headline_never_includes_weak(snapshot):
    """'Cross-checked' is the first two kinds of check only; same-source consistency (weak) never enters it."""
    assert build_catalog.cross_checked(build_catalog.topic_series(snapshot, "reserves")) == "0 %"
    for topic in build_catalog.TOPIC_ORDER:
        series = build_catalog.topic_series(snapshot, topic)
        if not series:
            continue
        pts = build_catalog.control_points(series)
        assessed = sum(pts[c] for c in build_catalog.CONTROLS if c != "unclassified")
        assert build_catalog.cross_checked(series) == build_catalog.pct(pts["strong"] + pts["annex_or_20f"], assessed)
        with_weak = build_catalog.pct(pts["strong"] + pts["annex_or_20f"] + pts["weak"], assessed)
        if pts["weak"] and with_weak != build_catalog.cross_checked(series):
            assert build_catalog.cross_checked(series) != with_weak, f"{topic}: weak added to the headline"
    assert set(build_catalog.FIRM) == {"strong", "annex_or_20f"}
    for source in snapshot["sources"].values():
        c = source["controls"]
        assert build_assets_share(c) == build_catalog.pct(c["strong"] + c["annex_or_20f"], source["data_points"] - c["unclassified"]) or c["unclassified"] == source["data_points"]


def build_assets_share(controls):
    spec = importlib.util.spec_from_file_location("build_assets", ROOT / "tools" / "build_assets.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.cross_checked_share(controls)


def test_readme_uses_the_plain_names_of_the_checks_and_keeps_the_api_identifiers():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for control, label in build_catalog.CONTROL_LABEL.items():
        assert label in readme, f"README.md lacks the name {label!r}"
        assert f"{label} (`{build_catalog.CONTROL_ID[control]}`)" in readme, f"{label!r} must carry its identifier in parentheses once"
    assert "Cross-checked" in readme and "**Verified**" not in readme, "the headline is 'Cross-checked'"
    for page in (ROOT / "docs" / "catalog").glob("*.md"):
        text = page.read_text(encoding="utf-8")
        assert not re.search(r"\| (strong|annex-or-20F|weak|none|not classified) \|$", text, flags=re.M), f"{page.name}: an identifier shows as the name"


def test_the_identifiers_of_the_api_did_not_change(snapshot):
    assert set(build_catalog.CONTROLS) == {"strong", "annex_or_20f", "weak", "none", "unclassified"}
    assert {s["control"] for s in snapshot["series"]} <= set(build_catalog.CONTROLS)


def test_topic_list_is_a_compact_table_and_the_detail_is_on_the_topic_pages(snapshot):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    block = readme[readme.index(build_catalog.START): readme.index(build_catalog.END)]
    assert "| Topic | Series | Sources | Years | Cross-checked % |" in block
    assert "Includes:" not in block, "the detail of each topic belongs to docs/catalog/<topic>.md"
    for topic in build_catalog.TOPIC_ORDER:
        if build_catalog.topic_series(snapshot, topic):
            page = (ROOT / build_catalog.topic_page(topic)).read_text(encoding="utf-8")
            assert "## Includes" in page or not any(g["topic"] == topic for g in json.loads((ROOT / "docs" / "catalog_highlights.json").read_text(encoding="utf-8"))["groups"])
