"""The numbers of the README block "Series and concepts" and of docs/concepts* must match docs/catalog_snapshot.json.

Offline. The numbers are read back from the markdown and compared with the snapshot, not with the generator.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def snapshot():
    return json.loads((ROOT / "docs" / "catalog_snapshot.json").read_text(encoding="utf-8"))


def n(text: str) -> int:
    return int(text.replace(",", "").replace("*", ""))


def rows(markdown: str, header: str):
    lines = markdown.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(header))
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        yield [c.strip() for c in line.strip("|").split(" | ")]


def test_readme_series_and_concepts_table(snapshot):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    series = snapshot["series"]
    table = {r[0].strip("*"): (n(r[1]), n(r[2])) for r in rows(readme, "| Source | Series | Distinct concepts |")}
    for key, info in snapshot["sources"].items():
        sub = [s for s in series if s["source"] == key]
        assert table[info["name"]] == (len(sub), len({s["concept"] for s in sub})), info["name"]
    assert table["All sources"] == (5324, 4157) == (len(series), len({s["concept"] for s in series}))
    points = sum(s["points"] for s in series)
    assert points == sum(i["data_points"] for i in snapshot["sources"].values()) == 119199
    assert f"**{len(series):,} series, {points:,} data points and 4,157 distinct concepts**" in readme


def test_concepts_pages_match_the_snapshot(snapshot):
    index = (ROOT / "docs" / "concepts.md").read_text(encoding="utf-8")
    table = list(rows(index, "| Topic |"))
    topics = {r[0] for r in table}
    assert len(table) == 12 and "**All topics**" in topics
    total_concepts = total_series = 0
    for r in table[:-1]:
        _, link = re.match(r"\[(.+)\]\((.+)\)", r[0]).groups()
        page = (ROOT / "docs" / link).read_text(encoding="utf-8")
        body = list(rows(page, "| Concept |"))
        assert body, link
        # series and concepts of the topic page add up to the index row and to the snapshot
        page_series = sum(n(b[2]) for b in body)
        assert page_series == n(r[2]) and len(body) == n(r[1]), link
        total_concepts += len(body)
        total_series += page_series
    assert (total_concepts, total_series) == (4157, 5324)
    assert (len({s["concept"] for s in snapshot["series"]}), len(snapshot["series"])) == (4157, 5324)


def test_topic_counts_against_the_snapshot(snapshot):
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_catalog", ROOT / "tools" / "build_catalog.py")
    bc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bc)
    for topic in bc.TOPIC_ORDER:
        sub = [s for s in snapshot["series"] if s["topic"] == topic]
        page = (ROOT / "docs" / "concepts" / f"{bc.topic_slug(topic)}.md").read_text(encoding="utf-8")
        body = list(rows(page, "| Concept |"))
        assert len(body) == len({s["concept"] for s in sub}), topic
        assert sum(n(b[2]) for b in body) == len(sub), topic


def test_concept_files_are_what_the_tool_generates():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_concepts", ROOT / "tools" / "build_concepts.py")
    bcn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bcn)
    snapshot = json.loads((ROOT / "docs" / "catalog_snapshot.json").read_text(encoding="utf-8"))
    for path, expected in bcn.concept_files(snapshot).items():
        assert path.read_text(encoding="utf-8") == expected, f"{path.name} is out of date; run: {bcn.REGENERATE}"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert bcn.render_block(snapshot) in readme, f"README block is out of date; run: {bcn.REGENERATE}"
