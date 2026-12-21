"""Coverage of the BDI (ebdi.pemex.com): how many tables are READ, PARTIAL and NOT READ, as a markdown report.

The input is the frame of ``pypemex.pemex_bdi_coverage()``: one row per menu entry with its state and the reason. A
table that is not READ keeps its reason in the report; nothing is dropped.
"""
from __future__ import annotations

import pandas as pd

STATES = ("READ", "PARTIAL", "NOT READ")


def coverage_counts(frame: pd.DataFrame) -> pd.DataFrame:
    """Entries, distinct codes and figures per branch and state."""
    rows = []
    for (branch, status), group in frame.groupby(["branch", "status"], sort=False):
        rows.append({"branch": branch, "status": status, "entries": len(group), "codes": group["code"].nunique(),
                     "cells": int(group.drop_duplicates("code")["cells"].sum())})
    return pd.DataFrame(rows, columns=["branch", "status", "entries", "codes", "cells"])


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def coverage_markdown(frame: pd.DataFrame) -> str:
    """Summary counts and one table per branch of the menu: code, title, state, figures, periods, unit, reason."""
    distinct = frame.drop_duplicates("code")
    out = ["## Totals", "", "| State | Menu entries | Distinct codes | Figures (cells) |", "|---|---|---|---|"]
    for state in STATES:
        e, d = frame[frame["status"] == state], distinct[distinct["status"] == state]
        out.append(f"| {state} | {len(e)} | {len(d)} | {int(d['cells'].sum()):,} |")
    out.append(f"| **All** | **{len(frame)}** | **{len(distinct)}** | **{int(distinct['cells'].sum()):,}** |")
    for branch in dict.fromkeys(frame["branch"]):
        part = frame[frame["branch"] == branch]
        counts = {s: int((part["status"] == s).sum()) for s in STATES}
        out += ["", f"## {branch}", "",
                f"{len(part)} entries: " + ", ".join(f"{counts[s]} {s}" for s in STATES) + ".", "",
                "| Code | Title | State | Figures | Rows | Periods | Unit | Reason |", "|---|---|---|---|---|---|---|---|"]
        for r in part.itertuples():
            span = f"{r.first_period}-{r.last_period}" if r.first_period else ""
            out.append(f"| `{r.code}` | {_cell(r.title)} | {r.status} | {r.cells:,} | {r.rows} | {span} | "
                       f"{_cell(r.unit)} | {_cell(r.reason)} |")
    return "\n".join(out) + "\n"
