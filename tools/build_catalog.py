"""Build the catalog documents of pypemex from ``docs/catalog_snapshot.json`` (metadata and counts only, no figures).

Modes (run from the repository root)::

    python tools/build_catalog.py render      # rewrite the AUTO block of README.md, docs/catalog.md and docs/catalog/ (default)
    python tools/build_catalog.py check       # exit 1 if README.md, docs/catalog.md or docs/catalog/ differ from what render would write
    python tools/build_catalog.py snapshot    # regenerate docs/catalog_snapshot.json from the library (needs the downloaded data)
    python tools/build_catalog.py snapshot --cache-dir .cache

``render`` and ``check`` use only the standard library. ``snapshot`` reads the library with its public functions
(``pm.coverage``, ``pm.coverage_by_topic``, ``pm.normalized_cells``, ``pm.homologation_controls``, ``pm.financials``,
``pm.shcp_table``, ``pm.pemex_statement_tables``, ``pm.calculations.list_formulas``) and a few of its catalog constants; it writes
names, units, years, sources, control types and counts. It never writes a figure.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "docs" / "catalog_snapshot.json"
HIGHLIGHTS = ROOT / "docs" / "catalog_highlights.json"
CATALOG_MD = ROOT / "docs" / "catalog.md"
CATALOG_DIR = ROOT / "docs" / "catalog"
README = ROOT / "README.md"
MAX_PAGE_BYTES = 400_000    # GitHub stops rendering a markdown file well before 1 MB; one page per topic stays under this
START, END = "<!-- AUTO:catalog-start -->", "<!-- AUTO:catalog-end -->"

REGENERATE = "python tools/build_catalog.py render"
REGENERATE_SNAPSHOT = "python tools/build_catalog.py snapshot --cache-dir .cache"

CONTROLS = ("strong", "annex_or_20f", "weak", "none", "unclassified")
CONTROL_LABEL = {"strong": "strong", "annex_or_20f": "annex-or-20F", "weak": "weak", "none": "none",
                 "unclassified": "not classified"}
VERIFIED = ("strong", "annex_or_20f", "weak")
SERIES_FIELDS = ("source", "concept", "label", "table", "topic", "unit", "currency", "first_year", "last_year",
                 "period_types", "points", "control")
SOURCE_FIELDS = ("name", "short", "covers", "count_unit", "cells_read", "documents", "data_points", "series",
                 "first_year", "last_year", "controls")
TOP_FIELDS = ("schema", "snapshot_date", "library_version", "formulas", "sources", "series")

SOURCES = ("pemex_annexes", "pemex_bdi", "pemex_statements", "sec", "shcp")
SOURCE_INFO = {
    "pemex_annexes": ("Pemex annexes", "annexes", "Quarterly and annual results annexes (income statement, balance sheet, cash flow, "
                                                   "debt, taxes and duties, operations), as Excel workbooks from pemex.com"),
    "pemex_bdi": ("Pemex BDI", "BDI", "Open-data tables of ebdi.pemex.com: production, refining, sales, foreign trade, reserves, "
                                      "indicators, since 1960 for some tables"),
    "pemex_statements": ("Audited financial statements", "PDFs", "Debt notes and cash-flow lines read from the audited PDFs on pemex.com"),
    "sec": ("SEC EDGAR", "SEC", "XBRL companyfacts of the 20-F and 6-K filings of Pemex (CIK 932782)"),
    "shcp": ("SHCP public finance", "SHCP", "Monthly public-finance series of the SHCP open-data file, 36 of them of the Pemex unit"),
}
TOPIC_ORDER = ("revenue", "financial_position", "cash_flow", "debt", "taxes_duties", "public_finance", "production",
               "refining_gasoline", "trade", "reserves", "other")
TOPIC_NAME = {
    "revenue": "Income statement, sales and segments",
    "financial_position": "Balance sheet",
    "cash_flow": "Cash flow",
    "debt": "Debt and financial result",
    "taxes_duties": "Taxes and duties",
    "public_finance": "Public finance (SHCP)",
    "production": "Production and wells",
    "refining_gasoline": "Refining, fuels and domestic sales",
    "trade": "Foreign trade",
    "reserves": "Reserves",
    "other": "Other operating data",
}


# --------------------------------------------------------------------------------------------------------------------
# helpers shared by render and the tests
# --------------------------------------------------------------------------------------------------------------------

def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def anchor(heading: str) -> str:
    """The GitHub anchor of a heading."""
    text = re.sub(r"[^\w\- ]", "", heading.lower())
    return text.replace(" ", "-")


def num(n: int) -> str:
    return f"{n:,}"


def years(first: int | None, last: int | None) -> str:
    if first is None:
        return "—"
    return str(first) if first == last else f"{first}–{last}"


def pct(part: int, whole: int) -> str:
    if not whole:
        return "—"
    value = 100.0 * part / whole
    if 0 < value < 0.1:
        return "<0.1 %"
    return f"{value:.1f} %" if 0 < value < 10 else f"{value:.0f} %"


def cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def source_short(snapshot: dict, key: str) -> str:
    return snapshot["sources"][key]["short"]


def _matches(series: dict, rule: dict) -> bool:
    """A highlight rule: every given key must match (regexes are searched, lists are membership tests)."""
    for field, wanted in rule.items():
        if field == "concept":
            if not re.search(wanted, series["concept"]):
                return False
        elif field == "label":
            if not re.search(wanted, series["label"], re.I):
                return False
        elif field == "table":
            if not re.search(wanted, series["table"], re.I):
                return False
        elif field == "source":
            if series["source"] not in wanted:
                return False
        elif field == "period_type":
            if wanted not in series["period_types"]:
                return False
        elif field == "currency":
            if series["currency"] != wanted:
                return False
        else:
            raise ValueError(f"unknown highlight rule field {field!r}")
    return True


def group_series(snapshot: dict, group: dict) -> list[dict]:
    """The real series a highlight group is made of (a series matching any of its rules)."""
    rules = group["match"] if isinstance(group["match"], list) else [group["match"]]
    return [s for s in snapshot["series"] if s["topic"] == group["topic"] and any(_matches(s, r) for r in rules)]


def topic_series(snapshot: dict, topic: str) -> list[dict]:
    return [s for s in snapshot["series"] if s["topic"] == topic]


def _span(series: list[dict]) -> tuple[int | None, int | None]:
    firsts = [s["first_year"] for s in series if s["first_year"] is not None]
    lasts = [s["last_year"] for s in series if s["last_year"] is not None]
    return (min(firsts) if firsts else None, max(lasts) if lasts else None)


def control_points(series: list[dict]) -> dict[str, int]:
    total = dict.fromkeys(CONTROLS, 0)
    for s in series:
        total[s["control"]] += s["points"]
    return total


def sources_of(snapshot: dict, series: list[dict]) -> str:
    present = {s["source"] for s in series}
    return ", ".join(source_short(snapshot, k) for k in SOURCES if k in present)


def topic_slug(topic: str) -> str:
    return anchor(TOPIC_NAME[topic])


def topic_page(topic: str) -> str:
    """Path of a topic page of the catalog, relative to the repository root."""
    return f"docs/catalog/{topic_slug(topic)}.md"


def verification_text(series: list[dict]) -> str:
    """'verified 15 % (strong 12 %, annex-or-20F 3 %); weak only 23 % (...)' over the data points that can be classified.

    "Verified" counts only the strong and annex-or-20F controls; the weak control (another table of the same source) is
    always stated apart, never inside the headline.
    """
    pts = control_points(series)
    classified = sum(pts[c] for c in CONTROLS if c != "unclassified")
    if not classified:
        return "not classified"
    firm = pts["strong"] + pts["annex_or_20f"]
    if firm:
        parts = ", ".join(f"{CONTROL_LABEL[c]} {pct(pts[c], classified)}" for c in ("strong", "annex_or_20f") if pts[c])
        text = f"verified {pct(firm, classified)} ({parts})"
    else:
        text = "no strong or annex-or-20F control"
    if pts["weak"]:
        text += f"; weak only {pct(pts['weak'], classified)} (another table of the same source)"
    if pts["unclassified"]:
        text += f"; {num(pts['unclassified'])} points not classified"
    return text


# --------------------------------------------------------------------------------------------------------------------
# render
# --------------------------------------------------------------------------------------------------------------------

def render_block(snapshot: dict, highlights: dict) -> str:
    """The text between the AUTO markers of the README: 'What you get' and 'What data you get, by topic'."""
    sources = snapshot["sources"]
    series_total = sum(s["series"] for s in sources.values())
    points_total = sum(s["data_points"] for s in sources.values())
    out = [START,
           "<!-- Generated by tools/build_catalog.py from docs/catalog_snapshot.json and docs/catalog_highlights.json. "
           f"Do not edit by hand; regenerate with: {REGENERATE} -->",
           "",
           "## What you get",
           "",
           "![Panel with the number of series, data points and sources, and the share of data points by type of control, "
           "per source](assets/stats.svg)",
           "",
           f"**{num(series_total)} series and {num(points_total)} data points** from 5 public sources, as of the snapshot of "
           f"{snapshot['snapshot_date']} (pypemex {snapshot['library_version']}). Counts are per source: the same figure can appear in "
           "several sources, so rows are not unique figures and the source rows do not add up to a number of distinct facts "
           "([how we count](#how-we-count)). The full list, one row per series: **[docs/catalog.md](docs/catalog.md)**.",
           "",
           "| Source | What it covers | Years | Series | Data points | Strong | Annex or 20-F | Weak | None |",
           "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for key in SOURCES:
        s = sources[key]
        c = s["controls"]
        classified = s["data_points"] - c["unclassified"]
        if classified:
            cols = [pct(c[k], s["data_points"]) for k in ("strong", "annex_or_20f", "weak", "none")]
        else:
            cols = ["not classified"] + ["—"] * 3
        if classified and c["unclassified"]:
            cols = [pct(c[k], s["data_points"]) for k in ("strong", "annex_or_20f", "weak", "none")]
        out.append(f"| {s['name']} | {s['covers']} | {years(s['first_year'], s['last_year'])} | {num(s['series'])} | "
                   f"{num(s['data_points'])} | " + " | ".join(cols) + " |")
    out += ["",
            "Data point: one published value cell that a series takes. The control columns are shares of the data points of the "
            "source, by the strongest control each series has ([how it is verified](#how-it-is-verified)); "
            "\"not classified\" means the library applies no control rule to that source.",
            "",
            "## What data you get, by topic",
            "",
            "One line per topic: series, sources, years and how verified (shares of the data points that have a control rule). "
            "Each item under \"Includes\" gives its number of series, sources and years; an item can overlap another.",
            ""]
    for topic in TOPIC_ORDER:
        series = topic_series(snapshot, topic)
        if not series:
            continue
        first, last = _span(series)
        head = (f"- **{TOPIC_NAME[topic]}**: {num(len(series))} series · {sources_of(snapshot, series)} · "
                f"{years(first, last)} · {verification_text(series)}.")
        used: set[int] = set()
        items = []
        for group in highlights["groups"]:
            if group["topic"] != topic:
                continue
            found = group_series(snapshot, group)
            if not found:
                continue
            used.update(id(s) for s in found)
            g_first, g_last = _span(found)
            items.append(f"{group['label']} ({num(len(found))}; {sources_of(snapshot, found)}; {years(g_first, g_last)})")
        rest = len(series) - len(used)
        text = head + " Includes: " + "; ".join(items) if items else head
        if rest > 0:
            text += f"; and {num(rest)} more in [the catalog]({topic_page(topic)})"
        out.append(text + ("." if items else ""))
    cross = [s for s in snapshot["series"] if "quarter" in s["period_types"] or "month" in s["period_types"]]
    if cross:
        q = [s for s in cross if "quarter" in s["period_types"]]
        m = [s for s in cross if "month" in s["period_types"]]
        f1, l1 = _span(q)
        f2, l2 = _span(m)
        out.append(f"- **Quarterly and monthly** (cuts across the topics above): {num(len(q))} quarterly series "
                   f"({sources_of(snapshot, q)}; {years(f1, l1)}) and {num(len(m))} monthly series ({sources_of(snapshot, m)}; "
                   f"{years(f2, l2)}); every row of the catalog lists its period types.")
    out += ["", END]
    return "\n".join(out)


GENERATED = f"<!-- Generated by tools/build_catalog.py from docs/catalog_snapshot.json. Do not edit by hand; regenerate with: {REGENERATE} -->"


def render_topic_page(snapshot: dict, topic: str) -> str:
    """One page of docs/catalog/: every series of one topic, grouped by source."""
    sources = snapshot["sources"]
    series = topic_series(snapshot, topic)
    out = [f"# {TOPIC_NAME[topic]}", "", GENERATED, "",
           f"{num(len(series))} series, {num(sum(s['points'] for s in series))} data points, snapshot of "
           f"{snapshot['snapshot_date']}. One row per series. [Back to the catalog index](../catalog.md) · "
           "[how we count](../../README.md#how-we-count) · [how it is verified](../../README.md#how-it-is-verified).", ""]
    for key in SOURCES:
        rows = sorted((s for s in series if s["source"] == key), key=lambda s: (s["concept"], s["unit"], s["currency"]))
        if not rows:
            continue
        out += [f"## {sources[key]['name']}", "",
                "| Concept | Published name | Table | Unit | Years | Period | Points | Control |",
                "|---|---|---|---|---|---|---:|---|"]
        for s in rows:
            unit = s["unit"] + (f" ({s['currency']})" if s["currency"] and s["currency"] not in s["unit"] else "")
            out.append(f"| `{cell(s['concept'])}` | {cell(s['label'])} | {cell(s['table'])} | {cell(unit)} | "
                       f"{years(s['first_year'], s['last_year'])} | {cell('/'.join(s['period_types']))} | {s['points']} | "
                       f"{CONTROL_LABEL[s['control']]} |")
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def render_catalog(snapshot: dict) -> str:
    """The index, docs/catalog.md: how to read the catalog and one link per topic page."""
    sources = snapshot["sources"]
    series_total = sum(s["series"] for s in sources.values())
    points_total = sum(s["data_points"] for s in sources.values())
    out = ["# Catalog of series",
           "",
           GENERATED,
           "",
           f"**{num(series_total)} series, {num(points_total)} data points**, snapshot of {snapshot['snapshot_date']} "
           f"(pypemex {snapshot['library_version']}). One row per series, one page per topic (in `docs/catalog/`), grouped by "
           "source inside each page. A series is a concept with its unit and its source; a data point is one published value "
           "cell. The same figure can appear in several sources, so the rows are not unique facts. Counting rules: "
           "[README, How we count](../README.md#how-we-count).",
           "",
           "- **Concept**: the identifier pypemex gives the series. Curated concepts have English names; concepts made by a rule "
           "keep the words the source prints (snake case, Spanish) after the table key.",
           "- **Published name**: the label of the row as the source prints it (the SEC tag for the SEC).",
           "- **Control**: `strong` (a published figure), `annex-or-20F` (another table of the annexes, or the 20-F, reproduces it), "
           "`weak` (another table of the same source), `none`, or `not classified` (no control rule for that source). "
           "Details: [README, How it is verified](../README.md#how-it-is-verified).",
           "- **Points**: data points in the series. **Period**: `annual`, `quarter`, `cumulative` (year to date), `instant` "
           "(a closing date) or `month`.",
           "",
           "## Topics",
           "",
           "| Topic | Series | Data points | Sources |",
           "|---|---:|---:|---|"]
    for topic in (t for t in TOPIC_ORDER if topic_series(snapshot, t)):
        series = topic_series(snapshot, topic)
        out.append(f"| [{TOPIC_NAME[topic]}](catalog/{topic_slug(topic)}.md) | {num(len(series))} | "
                   f"{num(sum(s['points'] for s in series))} | {sources_of(snapshot, series)} |")
    return "\n".join(out).rstrip("\n") + "\n"


def catalog_files(snapshot: dict) -> dict[Path, str]:
    """Every generated catalog file: the index and one page per topic."""
    files = {CATALOG_MD: render_catalog(snapshot)}
    for topic in (t for t in TOPIC_ORDER if topic_series(snapshot, t)):
        files[ROOT / topic_page(topic)] = render_topic_page(snapshot, topic)
    return files


def readme_with_block(readme: str, block: str) -> str:
    if START not in readme or END not in readme:
        raise SystemExit(f"README.md has no {START} ... {END} markers")
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return head + block + tail


def cmd_render(check: bool) -> int:
    snapshot, highlights = load_json(SNAPSHOT), load_json(HIGHLIGHTS)
    readme = README.read_text(encoding="utf-8")
    new_readme = readme_with_block(readme, render_block(snapshot, highlights))
    files = catalog_files(snapshot)
    stale = sorted(p for p in CATALOG_DIR.glob("*.md") if p not in files) if CATALOG_DIR.exists() else []
    if check:
        bad = [] if readme == new_readme else ["README.md"]
        bad += [str(p.relative_to(ROOT)).replace("\\", "/") for p, text in files.items()
                if not p.exists() or p.read_text(encoding="utf-8") != text]
        bad += [str(p.relative_to(ROOT)).replace("\\", "/") + " (no longer generated)" for p in stale]
        if bad:
            print(f"out of date: {', '.join(bad)}. Regenerate with: {REGENERATE}")
            return 1
        print("README.md and the catalog (docs/catalog.md, docs/catalog/) are up to date")
        return 0
    README.write_text(new_readme, encoding="utf-8", newline="\n")
    CATALOG_DIR.mkdir(exist_ok=True)
    for path, text in files.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    for path in stale:
        path.unlink()
    print(f"wrote README.md (AUTO block), docs/catalog.md and {len(files) - 1} topic pages ({len(snapshot['series'])} series)")
    return 0


# --------------------------------------------------------------------------------------------------------------------
# snapshot (needs the library and its downloaded data)
# --------------------------------------------------------------------------------------------------------------------

def _mode(values) -> str:
    values = [v for v in values if isinstance(v, str) and v.strip()]
    return Counter(values).most_common(1)[0][0] if values else ""


def _year_range(values) -> tuple[int | None, int | None]:
    found = [int(y) for v in values for y in re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", str(v))]
    return (min(found), max(found)) if found else (None, None)


def build_snapshot(cache_dir: str) -> dict:
    import datetime
    import warnings

    sys.path.insert(0, str(ROOT / "src"))
    import pandas as pd

    import pypemex as pm
    from pypemex import calculations as calc
    from pypemex.catalog.annex_tables import ANNEX_TABLES  # noqa: F401  (the F27 annex concepts are told apart by the controls)
    from pypemex.catalog.shcp import SHCP_PEMEX_SERIES  # noqa: F401
    from pypemex.catalog.topics import topic_of
    from pypemex.extract.edgar import extract_facts
    from pypemex.normalize.edgar import normalize_facts
    from pypemex.sources.edgar import companyfacts_path, load_companyfacts
    from pypemex.sources.pemex_annexes import resolve_cache
    from pypemex.sources.pemex_bdi import BDI_TABLES
    from pypemex.sources.shcp import SHCP_KEYS, SHCP_MAPPED_KEYS
    from pypemex.validate.topic_coverage import _annex_status, _control_status

    highlights = load_json(HIGHLIGHTS)
    overrides = highlights["topic_overrides"]
    warnings.simplefilter("ignore")
    cov = pm.coverage(cache_dir=cache_dir)
    bt = pm.coverage_by_topic(cache_dir=cache_dir)
    cells = pm.normalized_cells(cache_dir=cache_dir)
    controls = pm.homologation_controls(cache_dir=cache_dir)
    annex_rows = pm.financials(sources=["pemex_annexes"], version_policy="all", cache_dir=cache_dir)
    statement_rows = pd.concat([pm.pemex_statement_tables(cache_dir=cache_dir),
                                pm.pemex_debt_maturity_horizon(cache_dir=cache_dir)], ignore_index=True)
    shcp = pm.shcp_table(keys=list(SHCP_MAPPED_KEYS), cache_dir=cache_dir)
    sec = normalize_facts(extract_facts(load_companyfacts(companyfacts_path(resolve_cache(cache_dir)))), version_policy="all")

    status_of_control = {"previous": "strong", "verified:annex": "annex_or_20f", "verified:sec": "annex_or_20f",
                         "verified:bdi": "weak", "verified:shcp": "weak", "no_control": "none"}
    done = cells[cells["homologated"]].copy()

    def by_concept(frame: pd.DataFrame) -> dict[str, tuple[list[str], tuple[int | None, int | None]]]:
        out = {}
        for concept, group in frame.groupby("concept"):
            out[concept] = (sorted(set(group["period_type"])), _year_range(group["date"].dt.year))
        return out

    series: list[dict] = []

    def add(source, concept, label, table, topic, unit, currency, period_types, rng, points, control):
        series.append({"source": source, "concept": concept, "label": label, "table": table, "topic": topic, "unit": unit,
                       "currency": currency, "first_year": rng[0], "last_year": rng[1], "period_types": list(period_types),
                       "points": int(points), "control": control})

    # annexes: control per cell, as coverage_by_topic does, so the totals are the same
    annex_period = by_concept(annex_rows)
    a = done[done["source"] == "pemex_annexes"].copy()
    status = _annex_status(annex_rows, controls)
    where = a["location"].str.extract(r"^sheet (\d+) \| ([A-Z]+\d+)")
    a["control"] = [status_of_control[status.get((d, int(s), c), "no_control")]
                    for d, s, c in zip(a["document"], where[0], where[1])]
    a["topic"] = a["table_title"].map(topic_of)
    mapped_unit = annex_rows.groupby("concept")["unit"].agg(_mode).to_dict()
    for (concept, unit, currency), g in a.groupby(["concept", "unit", "currency"], dropna=False):
        if g["control"].nunique() > 1 or g["topic"].nunique() > 1:
            raise SystemExit(f"annex series {concept} mixes controls or topics; the catalog cannot give it one")
        types, concept_rng = annex_period[concept]
        rng = _year_range(g["period"]) if g["period"].astype(str).str.fullmatch(r"\d{4}").any() else concept_rng
        add("pemex_annexes", concept, _mode(g["row_label"]), _mode(g["table_title"]), g["topic"].iloc[0],
            unit or mapped_unit.get(concept, "") or "not stated", currency or "", types, rng, len(g), g["control"].iloc[0])

    # BDI: control per concept (the curated tables are strong; the rest by the controls of F27)
    cstat = _control_status(controls)
    b = done[done["source"] == "pemex_bdi"].copy()
    b["topic"] = b["table_title"].map(topic_of)
    for (concept, unit, currency), g in b.groupby(["concept", "unit", "currency"], dropna=False):
        code = g["table"].iloc[0]
        control = "strong" if code in BDI_TABLES else status_of_control[cstat.get(f"bdi|{concept}", "no_control")]
        if g["topic"].nunique() > 1:
            raise SystemExit(f"BDI series {concept} has cells in several topics")
        add("pemex_bdi", concept, _mode(g["row_label"]), f"{_mode(g['table_title'])} ({code})", g["topic"].iloc[0],
            unit or "not stated", currency or "", ["annual"], _year_range(g["period"]), len(g), control)

    # audited PDFs: topic by concept prefix, no control rule
    s_types = by_concept(statement_rows)
    for (concept, unit, currency), g in done[done["source"] == "pemex_statements"].groupby(["concept", "unit", "currency"], dropna=False):
        topic = next((t for prefix, t in overrides["pemex_statements"].items() if concept.startswith(prefix)), "other")
        types, rng = s_types.get(concept, (["annual"], _year_range(g["period"])))   # the dates of the rows, not the years of a horizon
        add("pemex_statements", concept, _mode(g["row_label"]), "", topic, unit or "not stated", currency or "", types,
            rng, len(g), "unclassified")

    # SEC: one series per concept and currency, topic from the override table
    for (concept, currency), g in sec.groupby(["concept", "currency"], dropna=False):
        add("sec", concept, _mode(g["original_label"]), "", overrides["sec"].get(concept, "other"), "units", currency or "",
            sorted(set(g["period_type"])), _year_range(g["date"].dt.year), len(g), "unclassified")

    # SHCP: the six series of F16 have a published-figure test (strong); the others have no control
    for concept, g in shcp.groupby("concept"):
        add("shcp", concept, _mode(g["original_label"]), "", "public_finance", _mode(g["unit"]), _mode(g["currency"]),
            ["month"], _year_range(g["date"].dt.year), len(g), "strong" if concept.split("|")[1] in SHCP_KEYS else "none")

    series.sort(key=lambda s: (SOURCES.index(s["source"]), s["topic"], s["concept"], s["unit"], s["currency"]))

    sources = {}
    cov_source = cov[cov["scope"] == "source"].set_index("source")
    for key in SOURCES:
        mine = [s for s in series if s["source"] == key]
        counts = dict.fromkeys(CONTROLS, 0)
        for s in mine:
            counts[s["control"]] += s["points"]
        documents = cov[(cov["source"] == key) & (cov["scope"] == "document")]
        first, last = _span(mine)
        name, short, covers = SOURCE_INFO[key]
        sources[key] = {"name": name, "short": short, "covers": covers, "count_unit": cov_source.loc[key, "unit"],
                        "cells_read": int(cov_source.loc[key, "cells"]), "documents": int(len(documents)),
                        "data_points": sum(s["points"] for s in mine), "series": len(mine), "first_year": first,
                        "last_year": last, "controls": counts}
        if sources[key]["data_points"] != int(cov_source.loc[key, "homologated"]):
            raise SystemExit(f"{key}: the series hold {sources[key]['data_points']} data points, coverage says "
                             f"{int(cov_source.loc[key, 'homologated'])}")
    # the control split must be the one of coverage_by_topic
    totals = bt[bt["topic"] == "(all)"].set_index("source")
    for key, (strong, annex, weak, none) in {"pemex_annexes": ("previous", "verified_annex", "verified_bdi", "no_control"),
                                             "pemex_bdi": ("previous", "verified_annex", "verified_bdi", "no_control"),
                                             "shcp": ("previous", "verified_annex", "verified_bdi", "no_control")}.items():
        got = sources[key]["controls"]
        want = {"strong": int(totals.loc[key, strong]), "annex_or_20f": int(totals.loc[key, annex] + totals.loc[key, "verified_sec"]),
                "weak": int(totals.loc[key, weak] + totals.loc[key, "verified_shcp"]), "none": int(totals.loc[key, none])}
        if {k: got[k] for k in want} != want:
            raise SystemExit(f"{key}: control split {got} differs from coverage_by_topic {want}")
    return {"schema": 1, "snapshot_date": datetime.date.today().isoformat(), "library_version": pm.__version__,
            "formulas": int(len(calc.list_formulas())), "sources": sources, "series": series}


def write_snapshot(snapshot: dict) -> None:
    lines = ["{", f'"schema": {snapshot["schema"]},', f'"snapshot_date": {json.dumps(snapshot["snapshot_date"])},',
             f'"library_version": {json.dumps(snapshot["library_version"])},', f'"formulas": {snapshot["formulas"]},',
             '"sources": ' + json.dumps(snapshot["sources"], ensure_ascii=False, indent=1) + ",", '"series": [']
    lines += [json.dumps(s, ensure_ascii=False, separators=(",", ":")) + ("," if i < len(snapshot["series"]) - 1 else "")
              for i, s in enumerate(snapshot["series"])]
    lines += ["]", "}"]
    SNAPSHOT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", nargs="?", default="render", choices=("render", "check", "snapshot"))
    parser.add_argument("--cache-dir", default=".cache", help="cache folder of the downloaded data (snapshot mode)")
    args = parser.parse_args(argv)
    if args.mode == "snapshot":
        snapshot = build_snapshot(args.cache_dir)
        write_snapshot(snapshot)
        print(f"wrote docs/catalog_snapshot.json: {len(snapshot['series'])} series; then run: {REGENERATE}")
        return 0
    return cmd_render(check=args.mode == "check")


if __name__ == "__main__":
    sys.exit(main())
