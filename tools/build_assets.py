"""Build the figures of the README that come from data: ``assets/stats.svg``, ``terminal.svg``, ``glance.svg``,
``data-flow.svg`` and the verification table.

Everything is computed from ``docs/catalog_snapshot.json`` (names, units, years and counts only, no figures) and, for the
terminal window, from ``docs/terminal_capture.json`` (the literal output of a real run, see ``tools/capture_terminal.py``);
no number is typed by hand. The other pictures of ``assets/`` (banner, before-after) are drawn by hand and carry no figures.

Modes (run from the repository root, standard library only)::

    python tools/build_assets.py render   # write the four generated SVG files and the AUTO:verification block of README.md (default)
    python tools/build_assets.py check    # exit 1 if any of them differs from what render would write
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS_SVG = ROOT / "assets" / "stats.svg"
TERMINAL_SVG = ROOT / "assets" / "terminal.svg"
GLANCE_SVG = ROOT / "assets" / "glance.svg"
FLOW_SVG = ROOT / "assets" / "data-flow.svg"
CAPTURE = ROOT / "docs" / "terminal_capture.json"
README = ROOT / "README.md"
START, END = "<!-- AUTO:verification-start -->", "<!-- AUTO:verification-end -->"
REGENERATE = "python tools/build_assets.py render"

_spec = importlib.util.spec_from_file_location("build_catalog", ROOT / "tools" / "build_catalog.py")
catalog = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("build_catalog", catalog)
_spec.loader.exec_module(catalog)

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
# fill, text colour inside the segment
COLOURS = {
    "strong": ("#38bdf8", "#04202e"),
    "annex_or_20f": ("#818cf8", "#0f1233"),
    "weak": ("#fbbf24", "#2b1d00"),
    "none": ("#64748b", "#ffffff"),
    "unclassified": ("#1e293b", "#e2e8f0"),
}


def _t(x: float, y: float, text: str, size: int, fill: str, weight: str = "400", anchor: str = "start") -> str:
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(text)}</text>')


def cross_checked_share(controls: dict[str, int]) -> str:
    """Cross-checked: the first two kinds of check over the assessed data points; "same-source consistency only" is never part of it."""
    assessed = sum(controls[c] for c in catalog.CONTROLS if c != "unclassified")
    if not assessed:
        return "not assessed"
    return catalog.pct(sum(controls[c] for c in catalog.FIRM), assessed)


def render_stats(snapshot: dict) -> str:
    sources = snapshot["sources"]
    series_total = sum(sources[k]["series"] for k in catalog.SOURCES)
    points_total = sum(sources[k]["data_points"] for k in catalog.SOURCES)
    width, height = 1200, 592
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'role="img" aria-labelledby="t d" font-family="{FONT}">',
           "<title id=\"t\">pypemex at a glance</title>",
           f'<desc id="d">{num_desc(series_total, points_total, snapshot)}</desc>',
           f'<rect width="{width}" height="{height}" rx="18" fill="#0b1220"/>',
           f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="17" fill="none" stroke="#1e293b" stroke-width="2"/>']
    tiles = [(catalog.num(series_total), "series"), (catalog.num(points_total), "data points"),
             (str(len(catalog.SOURCES)), "public sources"),
             (snapshot["snapshot_date"], f"snapshot date, pypemex {snapshot['library_version']}")]
    for i, (big, small) in enumerate(tiles):
        x = 40 + i * 285
        out += [f'<rect x="{x}" y="36" width="265" height="104" rx="12" fill="#111b30" stroke="#24344f"/>',
                _t(x + 20, 88, big, 38, "#e2f3ff", "700"), _t(x + 20, 120, small, 16, "#9fb3cc")]
    out += [_t(40, 188, "Share of data points by type of control, per source", 20, "#e2f3ff", "600"),
            _t(40, 212, "Bar length: the data points of the source. Cross-checked = the first two kinds of check; same-source consistency is shown apart.", 14, "#9fb3cc")]
    bar_x, bar_w = 330, 640
    for i, key in enumerate(catalog.SOURCES):
        s = sources[key]
        y = 240 + i * 52
        total = s["data_points"]
        out.append(_t(40, y + 20, s["name"], 16, "#e2e8f0"))
        x = float(bar_x)
        for control in catalog.CONTROLS:
            n = s["controls"][control]
            if not n:
                continue
            w = bar_w * n / total
            fill, ink = COLOURS[control]
            stroke = ' stroke="#64748b" stroke-dasharray="4 3"' if control == "unclassified" else ""
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="28" fill="{fill}"{stroke}/>')
            if w >= 54:
                out.append(_t(x + w / 2, y + 19, catalog.pct(n, total), 13, ink, "600", "middle"))
            x += w
        out.append(_t(bar_x + bar_w + 24, y + 20, cross_checked_share(s["controls"]), 16, "#e2f3ff", "600"))
    out.append(_t(bar_x + bar_w + 24, 232, "cross-checked", 13, "#9fb3cc"))
    lx, ly = 40, 522
    for n, control in enumerate(catalog.CONTROLS):
        fill, _ = COLOURS[control]
        stroke = ' stroke="#64748b" stroke-dasharray="4 3"' if control == "unclassified" else ""
        label = f"{catalog.CONTROL_LABEL[control]} ({catalog.CONTROL_ID[control]})"
        if n == 2:                                   # second row of the legend
            lx, ly = 40, 552
        out += [f'<rect x="{lx}" y="{ly}" width="16" height="16" rx="3" fill="{fill}"{stroke}/>', _t(lx + 24, ly + 13, label, 14, "#cbd5e1")]
        lx += 60 + 8 * len(label)
    out.append("</svg>")
    return "\n".join(out) + "\n"


MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SYNTAX = {"kw": "#ff7b72", "fn": "#d2a8ff", "str": "#a5d6ff", "param": "#79c0ff", "comment": "#8b949e", "plain": "#c9d1d9",
          "dollar": "#3fb950", "prompt": "#58a6ff"}
TOKEN = re.compile(r"(?P<comment>#.*)|(?P<str>\"[^\"]*\"|'[^']*')|(?P<param>\b[a-z_]+(?==))|(?P<kw>\b(?:import|as)\b)"
                   r"|(?P<fn>\b[A-Za-z_]\w*(?=\())|(?P<num>\b\d+\b)")
SHOWN_COLUMNS = 8


def _tokens(code: str) -> list[tuple[str, str]]:
    out, pos = [], 0
    for m in TOKEN.finditer(code):
        if m.start() > pos:
            out.append(("plain", code[pos:m.start()]))
        out.append(("param" if m.lastgroup == "num" else m.lastgroup, m.group()))
        pos = m.end()
    if pos < len(code):
        out.append(("plain", code[pos:]))
    return out


def terminal_lines(capture: dict) -> list[list[tuple[str, str]]]:
    """The lines of the window as (colour kind, text) tokens. The output lines are the stored output of a real run."""
    cache = capture["cache_dir"]
    shown = capture["columns"][:SHOWN_COLUMNS]
    columns = "[" + ", ".join(repr(c) for c in shown) + (", ...]" if len(capture["columns"]) > len(shown) else "]")
    cov_cols = ", ".join(f'"{c}"' for c in capture["coverage_columns"])

    def code(text: str) -> list[tuple[str, str]]:
        return [("prompt", ">>> ")] + _tokens(text)

    lines = [[("dollar", "$ "), ("fn", "pip"), ("plain", " install "), ("str", "git+https://github.com/ValenciaFCarlos/pypemex")],
             [("dollar", "$ "), ("plain", "python")],
             code("import pypemex as pm"),
             code(f'df = pm.financials(sources=["pemex_annexes"], cache_dir="{cache}")'),
             code("print(df.columns.tolist())"),
             [("plain", columns)],
             [("comment", f'# {len(capture["columns"])} columns in all; the list is cut at "..."')],
             code('line = pm.series(df, "net_result", currency="MXN", period_type="annual", from_year=2019)'),
             code(f'cov = pm.coverage(sources=["pemex_annexes"], cache_dir="{cache}")'),
             code(f"print(cov[[{cov_cols}]].head(3))")]
    lines += [[("plain", row)] for row in capture["coverage_output"].split("\n")]
    lines.append([("comment", "# row 0 is the whole source; the other rows are single workbooks")])
    return lines


def render_terminal(capture: dict) -> str:
    lines = terminal_lines(capture)
    width, top, step = 1000, 82, 23
    height = top + step * len(lines) + 56
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'role="img" aria-labelledby="t d" font-family="{MONO}">',
           '<title id="t">pypemex in a Python session</title>',
           '<desc id="d">A terminal window: pip install from GitHub, then a Python session that loads the Pemex annexes with '
           'pm.financials, prints the column names of the table, builds an annual series and prints the coverage counts of the annexes. '
           'The output is the literal output of a real run; only column names and counts are shown.</desc>',
           f'<rect width="{width}" height="{height}" rx="12" fill="#0d1117"/>',
           f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="11" fill="none" stroke="#30363d" stroke-width="2"/>',
           f'<path d="M1 45 L1 13 Q1 1 13 1 L{width - 13} 1 Q{width - 1} 1 {width - 1} 13 L{width - 1} 45 Z" fill="#161b22"/>',
           f'<line x1="1" y1="45" x2="{width - 1}" y2="45" stroke="#30363d"/>']
    for i, colour in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        out.append(f'<circle cx="{26 + i * 22}" cy="23" r="6.5" fill="{colour}"/>')
    out.append(_t(width / 2, 28, "pypemex · python session", 13, "#8b949e", "400", "middle"))
    for n, tokens in enumerate(lines):
        spans = "".join(f'<tspan fill="{SYNTAX[kind]}">{escape(text)}</tspan>' for kind, text in tokens)
        out.append(f'<text x="28" y="{top + n * step}" font-size="14" xml:space="preserve">{spans}</text>')
    out.append(f'<line x1="1" y1="{height - 40}" x2="{width - 1}" y2="{height - 40}" stroke="#30363d"/>')
    out.append(_t(28, height - 15, "Unofficial · not affiliated with Pemex · MIT", 12, "#8b949e"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


CARDS = (("#38bdf8", "#0c2433"), ("#a78bfa", "#1d1a36"), ("#34d399", "#0c2a22"), ("#fbbf24", "#2c2410"))


def render_glance(snapshot: dict) -> str:
    sources = snapshot["sources"]
    series_total = sum(sources[k]["series"] for k in catalog.SOURCES)
    points_total = sum(sources[k]["data_points"] for k in catalog.SOURCES)
    cards = [(str(len(catalog.SOURCES)), "sources", "official public sources"),
             (catalog.num(series_total), "series", "one per concept, unit and source"),
             (catalog.num(points_total), "data points", "published value cells"),
             (str(snapshot["formulas"]), "formulas", "plain Python you can read")]
    width, height, card_w, gap = 1200, 214, 270, 20
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'role="img" aria-labelledby="t d" font-family="{FONT}">',
           '<title id="t">pypemex at a glance</title>',
           f'<desc id="d">{"; ".join(f"{big} {label}" for big, label, _ in cards)}. Snapshot of {snapshot["snapshot_date"]}, '
           f'pypemex {snapshot["library_version"]}.</desc>',
           f'<rect width="{width}" height="{height}" rx="14" fill="#0d1117"/>',
           f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="13" fill="none" stroke="#30363d" stroke-width="2"/>']
    for i, ((big, label, sub), (colour, tint)) in enumerate(zip(cards, CARDS)):
        x = 30 + i * (card_w + gap)
        out += [f'<rect x="{x}" y="28" width="{card_w}" height="124" rx="12" fill="{tint}" stroke="{colour}" stroke-width="2"/>',
                _t(x + 28, 82, big, 40, colour, "700"), _t(x + 28, 108, label, 18, "#e6edf3", "600"), _t(x + 28, 132, sub, 13, "#9da7b3")]
    out.append(_t(30, 184, f"Snapshot of {snapshot['snapshot_date']} · pypemex {snapshot['library_version']} · counts per source, not distinct facts", 13, "#8b949e"))
    out.append("</svg>")
    return "\n".join(out) + "\n"


FLOW_SOURCES = (("SHCP", "hacienda.gob.mx"), ("SEC EDGAR", "sec.gov/edgar"), ("Quarterly annexes", "pemex.com"),
                ("Annual audited PDFs", "pemex.com"), ("BDI", "ebdi.pemex.com"))
AMBER, CYAN, INDIGO, VIOLET, GREEN, PINK = "#fbbf24", "#22d3ee", "#818cf8", "#c084fc", "#34d399", "#f472b6"


def _box(x: int, y: int, w: int, h: int, colour: str, tint: str, dashed: bool = False) -> str:
    dash = ' stroke-dasharray="8 6"' if dashed else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{tint}" stroke="{colour}" stroke-width="2"{dash}/>'


def render_flow(snapshot: dict) -> str:
    width, height = 1200, 640
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
           f'role="img" aria-labelledby="t d" font-family="{FONT}">',
           '<title id="t">How the data flows through pypemex</title>',
           '<desc id="d">Five official public sources (SHCP, SEC EDGAR, quarterly annexes, annual audited PDFs, BDI). SEC, annexes, PDFs and BDI '
           'have a raw layer and go from it straight to the homologated layer; the SHCP has no public raw layer and goes to the homologated layer directly. '
           'A separate normalized layer reads every cell with a figure of the raw layer of annexes, PDFs and BDI and gives it a stable cell_id; '
           'it also copies the concept of the cells a mapper takes, by cell address, and leaves the rest without concept. It is not a step of the tables. '
           'The homologated layer, which covers only the cells a mapper takes, ends in the pypemex tables. Apart, with a dashed border, '
           f'pypemex.calculations holds {snapshot["formulas"]} formulas; the core never imports it. Everything is cached locally and every row keeps its source.</desc>',
           '<defs>',
           '<marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#8b949e"/></marker>',
           f'<marker id="s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{AMBER}"/></marker>',
           f'<marker id="i" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{INDIGO}"/></marker>',
           f'<marker id="p" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{PINK}"/></marker>',
           '</defs>',
           f'<rect width="{width}" height="{height}" rx="14" fill="#0d1117"/>',
           f'<rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="13" fill="none" stroke="#30363d" stroke-width="2"/>',
           _t(30, 44, "From public source to table", 22, "#e6edf3", "700"),
           _t(30, 92, "FIVE OFFICIAL SOURCES", 12, AMBER, "700"), _t(310, 92, "LAYERS", 12, "#8b949e", "700"),
           _t(960, 92, "OUTPUT", 12, GREEN, "700")]
    centres = []
    for i, (name, domain) in enumerate(FLOW_SOURCES):
        y = 106 + i * 70
        centres.append(y + 29)
        out += [_box(30, y, 230, 58, AMBER, "#2c2410"), _t(48, y + 26, name, 16, "#fde68a", "600"), _t(48, y + 46, domain, 13, "#d6c28a")]
    mid = 250
    for cy in centres[1:]:
        out.append(f'<path d="M262 {cy} C 290 {cy}, 280 {mid}, 308 {mid}" fill="none" stroke="#8b949e" stroke-width="2"/>')
    layers = ((310, CYAN, "#0c2a30", "raw", ["As the source", "publishes it", "nothing mapped"]),
              (730, VIOLET, "#26183a", "homologated", ["Curated concept,", "unit corrected,", "check recorded"]))
    for x, colour, tint, title, rows in layers:
        out += [_box(x, 170, 180, 160, colour, tint), _t(x + 90, 204, title, 18, colour, "700", "middle")]
        out += [_t(x + 90, 236 + j * 24, row, 14, "#e6edf3" if j < 2 else "#9da7b3", "400", "middle") for j, row in enumerate(rows)]
    out += [_box(520, 360, 180, 90, INDIGO, "#1a1c38"), _t(610, 390, "normalized", 18, INDIGO, "700", "middle"),
            _t(610, 414, "Every cell with a figure", 14, "#e6edf3", "400", "middle"), _t(610, 436, "gets a stable cell_id", 14, "#e6edf3", "400", "middle"),
            # SHCP: no public raw layer, straight to homologated
            f'<path d="M262 135 L820 135 L820 168" fill="none" stroke="{AMBER}" stroke-width="2.5" marker-end="url(#s)"/>',
            _t(540, 126, "SHCP: no public raw layer, mapped directly", 13, "#fde68a", "400", "middle"),
            # raw -> homologated (SEC, annexes, PDFs, BDI)
            _t(610, 240, "SEC, annexes, PDFs, BDI", 12, "#9da7b3", "400", "middle"),
            _t(610, 270, "only the cells a mapper takes", 12, "#9da7b3", "400", "middle"),
            # raw -> normalized (annexes, PDFs, BDI)
            f'<path d="M400 332 C 400 400, 450 405, 518 405" fill="none" stroke="{INDIGO}" stroke-width="2.5" marker-end="url(#i)"/>',
            _t(412, 376, "all cells", 12, "#a5b4fc"),
            # homologated -> normalized: the concept of the mapped cells is copied by cell address
            f'<path d="M820 332 C 820 400, 770 405, 702 405" fill="none" stroke="{INDIGO}" stroke-width="2" stroke-dasharray="6 5" marker-end="url(#i)"/>',
            _t(830, 374, "copies the concept", 13, "#a5b4fc")]
    out += [_box(960, 170, 210, 160, GREEN, "#0c2a22"), _t(1065, 204, "pypemex tables", 18, GREEN, "700", "middle"),
            _t(1065, 236, "pm.financials()", 14, "#e6edf3", "400", "middle"), _t(1065, 260, "and the other table", 14, "#e6edf3", "400", "middle"),
            _t(1065, 284, "functions", 14, "#e6edf3", "400", "middle"), _t(1065, 308, "one row per datum", 14, "#9da7b3", "400", "middle")]
    for x1, x2 in ((492, 728), (912, 958)):
        out.append(f'<line x1="{x1}" y1="250" x2="{x2}" y2="250" stroke="#8b949e" stroke-width="3" marker-end="url(#a)"/>')
    out += [_box(540, 470, 630, 130, PINK, "#2a1424", dashed=True), _t(570, 506, "pypemex.calculations", 20, PINK, "700"),
            _t(570, 534, f'{snapshot["formulas"]} formulas, plain Python you can read and replace', 14, "#e6edf3"),
            _t(570, 558, "Derived rows are marked derived=True and record formula and inputs", 13, "#9da7b3"),
            _t(570, 582, "Optional: the core never imports it", 13, "#9da7b3"),
            f'<path d="M1065 332 L1065 468" fill="none" stroke="{PINK}" stroke-width="2.5" stroke-dasharray="6 5" marker-end="url(#p)"/>',
            _t(1077, 408, "reads the tables", 13, "#f9a8d4"),
            '<rect x="30" y="500" width="480" height="72" rx="12" fill="#161b22" stroke="#30363d" stroke-width="2"/>',
            _t(54, 530, "Cached locally", 18, "#e6edf3", "700"), _t(54, 556, "Every row keeps its source", 14, "#9da7b3"),
            "</svg>"]
    return "\n".join(out) + "\n"


def num_desc(series_total: int, points_total: int, snapshot: dict) -> str:
    rows = "; ".join(f"{snapshot['sources'][k]['name']} {cross_checked_share(snapshot['sources'][k]['controls'])}" for k in catalog.SOURCES)
    return (f"{catalog.num(series_total)} series and {catalog.num(points_total)} data points from {len(catalog.SOURCES)} public sources, "
            f"snapshot of {snapshot['snapshot_date']}. Cross-checked share of data points (checked against a published figure or against another Pemex document) per source: {escape(rows)}.")


def render_verification(snapshot: dict) -> str:
    """The README table: data points per source and type of control, with counts and shares."""
    out = [START,
           f"<!-- Generated by tools/build_assets.py from docs/catalog_snapshot.json. Do not edit by hand; regenerate with: {REGENERATE} -->",
           "",
           f"Data points per source and kind of check, snapshot of {snapshot['snapshot_date']}. **Cross-checked** is only the sum of the "
           "first two columns; **same-source consistency only** is listed apart and is not counted as cross-checked.",
           "",
           "| Source | Data points | " + " | ".join(catalog.CONTROL_LABEL[c] for c in catalog.FIRM) + " | **Cross-checked** (first two) | "
           + " | ".join(catalog.CONTROL_LABEL[c] for c in ("weak", "none", "unclassified")) + " |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for key in catalog.SOURCES:
        s = snapshot["sources"][key]
        c, total = s["controls"], s["data_points"]

        def col(n: int) -> str:
            return f"{catalog.num(n)} ({catalog.pct(n, total)})" if n else "0"

        verified = c["strong"] + c["annex_or_20f"]
        out.append(f"| {s['name']} | {catalog.num(total)} | {col(c['strong'])} | {col(c['annex_or_20f'])} | "
                   f"**{col(verified) if total - c['unclassified'] else 'not assessed'}** | {col(c['weak'])} | {col(c['none'])} | "
                   f"{col(c['unclassified'])} |")
    out += ["", END]
    return "\n".join(out)


def readme_with_verification(readme: str, block: str) -> str:
    if START not in readme or END not in readme:
        raise SystemExit(f"README.md has no {START} ... {END} markers")
    head, rest = readme.split(START, 1)
    _, tail = rest.split(END, 1)
    return head + block + tail


def generated(snapshot: dict) -> dict[Path, str]:
    capture = json.loads(CAPTURE.read_text(encoding="utf-8"))
    return {STATS_SVG: render_stats(snapshot), TERMINAL_SVG: render_terminal(capture), GLANCE_SVG: render_glance(snapshot),
            FLOW_SVG: render_flow(snapshot)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", nargs="?", default="render", choices=("render", "check"))
    args = parser.parse_args(argv)
    snapshot = catalog.load_json(catalog.SNAPSHOT)
    svgs = generated(snapshot)
    readme = README.read_text(encoding="utf-8")
    new_readme = readme_with_verification(readme, render_verification(snapshot))
    if args.mode == "check":
        bad = [f"assets/{p.name}" for p, svg in svgs.items() if not p.exists() or p.read_text(encoding="utf-8") != svg]
        if readme != new_readme:
            bad.append("README.md (AUTO:verification block)")
        if bad:
            print(f"out of date: {', '.join(bad)}. Regenerate with: {REGENERATE}")
            return 1
        print("the generated SVG files and the verification table are up to date")
        return 0
    STATS_SVG.parent.mkdir(exist_ok=True)
    for path, svg in svgs.items():
        path.write_text(svg, encoding="utf-8", newline="\n")
    README.write_text(new_readme, encoding="utf-8", newline="\n")
    print("wrote " + ", ".join(f"assets/{p.name}" for p in svgs) + " and the AUTO:verification block of README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
