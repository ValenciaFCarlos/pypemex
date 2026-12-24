"""Writes docs/homologation_plan.md: per topic, the BDI tables and annex tables with their cells not yet homologated.

Run with the repository cache filled:  python tools/homologation_plan.py [output.md]
Reads ``pm.normalized_cells()`` (the annexes and the BDI); the figures are the ones ``pm.coverage()`` counts.
"""
from __future__ import annotations

import sys

import pandas as pd

import pypemex as pm
from pypemex.catalog.topics import TOPICS, topic_of

ORDER = ["debt", "cash_flow", "revenue", "taxes_duties", "production", "refining_gasoline", "trade", "reserves",
         "financial_position", "other"]


def plan_frames(cache_dir=".cache") -> tuple[pd.DataFrame, pd.DataFrame]:
    bdi = pm.normalized_cells(sources=["pemex_bdi"], cache_dir=cache_dir)
    annex = pm.normalized_cells(sources=["pemex_annexes"], cache_dir=cache_dir)
    for frame in (bdi, annex):
        frame["topic"] = frame["table_title"].map(topic_of)
        frame["open"] = ~frame["homologated"].astype(bool)
    return bdi, annex


def render(bdi: pd.DataFrame, annex: pd.DataFrame) -> str:
    out = ["# Homologation plan (F27)", "",
           "Read with `python tools/homologation_plan.py` over the repository cache, before any new concept of F27. "
           "A cell is *open* when no concept takes it (`pm.coverage()` counts the same cells). Topics are the ones a user "
           "searches first; a topic is a grouping for this plan and the coverage report, not a concept "
           "(`pypemex.catalog.topics`). Within each topic the tables are ordered by open cells.", "",
           "## Priority: topics by open cells", "",
           "| # | Topic | BDI tables | BDI cells | BDI open | Annex tables | Annex cells | Annex open |",
           "|---:|---|---:|---:|---:|---:|---:|---:|"]
    rows = []
    for topic in ORDER:
        b, a = bdi[bdi["topic"] == topic], annex[annex["topic"] == topic]
        rows.append((topic, b["table"].nunique(), len(b), int(b["open"].sum()), a["table_title"].nunique(), len(a),
                     int(a["open"].sum())))
    for rank, r in enumerate(sorted(rows, key=lambda r: -(r[3] + r[6])), 1):
        out.append(f"| {rank} | `{r[0]}` | {r[1]} | {r[2]:,} | {r[3]:,} | {r[4]} | {r[5]:,} | {r[6]:,} |")
    out.append("")
    for topic in ORDER:
        b, a = bdi[bdi["topic"] == topic], annex[annex["topic"] == topic]
        if b.empty and a.empty:
            continue
        out += [f"## `{topic}`: {TOPICS[topic]}", ""]
        if not b.empty:
            g = (b.groupby("table").agg(title=("table_title", "first"), cells=("value", "size"), open=("open", "sum"),
                                         unit=("unit", lambda s: "; ".join(sorted({u for u in s if u})[:3]))))
            out += ["BDI tables (code, cells, open cells):", "", "| Code | Title | Cells | Open | Unit as printed |",
                    "|---|---|---:|---:|---|"]
            for code, r in g.sort_values("open", ascending=False).iterrows():
                out.append(f"| `{code}` | {r['title']} | {r['cells']:,} | {int(r['open']):,} | {r['unit']} |")
            out.append("")
        if not a.empty:
            g = (a.groupby("table_title").agg(documents=("document", "nunique"), cells=("value", "size"), open=("open", "sum")))
            out += ["Annex tables (all 24 default workbooks):", "", "| Table title | Workbooks | Cells | Open |", "|---|---:|---:|---:|"]
            for title, r in g.sort_values("open", ascending=False).iterrows():
                out.append(f"| {title} | {r['documents']} | {r['cells']:,} | {int(r['open']):,} |")
            out.append("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    bdi_frame, annex_frame = plan_frames()
    target = sys.argv[1] if len(sys.argv) > 1 else "docs/homologation_plan.md"
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(render(bdi_frame, annex_frame))
