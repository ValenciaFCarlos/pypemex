"""Build the figures of the README that come from data: ``assets/stats.svg`` and the verification table.

Everything is computed from ``docs/catalog_snapshot.json`` (names, units, years and counts only, no figures); nothing is typed by
hand. The other pictures of ``assets/`` (banner, before-after, data-flow) are drawn by hand and carry no figures.

Modes (run from the repository root, standard library only)::

    python tools/build_assets.py render   # write assets/stats.svg and the AUTO:verification block of README.md (default)
    python tools/build_assets.py check    # exit 1 if either differs from what render would write
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS_SVG = ROOT / "assets" / "stats.svg"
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", nargs="?", default="render", choices=("render", "check"))
    args = parser.parse_args(argv)
    snapshot = catalog.load_json(catalog.SNAPSHOT)
    svg = render_stats(snapshot)
    readme = README.read_text(encoding="utf-8")
    new_readme = readme_with_verification(readme, render_verification(snapshot))
    if args.mode == "check":
        bad = []
        if not STATS_SVG.exists() or STATS_SVG.read_text(encoding="utf-8") != svg:
            bad.append("assets/stats.svg")
        if readme != new_readme:
            bad.append("README.md (AUTO:verification block)")
        if bad:
            print(f"out of date: {', '.join(bad)}. Regenerate with: {REGENERATE}")
            return 1
        print("assets/stats.svg and the verification table are up to date")
        return 0
    STATS_SVG.parent.mkdir(exist_ok=True)
    STATS_SVG.write_text(svg, encoding="utf-8", newline="\n")
    README.write_text(new_readme, encoding="utf-8", newline="\n")
    print("wrote assets/stats.svg and the AUTO:verification block of README.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
