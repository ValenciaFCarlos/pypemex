"""F27: coverage by cells, per source and topic, with the new concepts split by control.

Same cells and same notion of *homologated* as ``cell_coverage`` (a cell counts once, however many concepts take it).
Each homologated cell is one of:

* ``previous``: taken by a concept that existed before F27 (the curated concepts and the eight BDI tables, each with
  its tests in ``docs/control_figures.md``);
* ``verified``: taken by a concept added in F27 whose series is reproduced by another published table or by the 20-F
  (``validate.homologation_control``);
* ``no_control``: taken by a concept added in F27 with no published figure to compare with. It is homologated (it has
  a concept, a unit and a period as printed) and it is **not** counted as verified.

F28: ``verified`` is split by the kind of figure that reproduces the concept (``verified_bdi``: another table of the BDI,
``verified_annex``: an annex, ``verified_sec``: the 20-F, ``verified_shcp``: another SHCP series, not used by the rule since a
row is never controlled by its own table) and the SHCP file is a third source, by cells = rows of the file with a figure.
The SHCP rows are ``previous`` for the six series of F16 (each has a published-figure test in ``docs/shcp_discovery.md``).
"""
from __future__ import annotations

import pandas as pd

from pypemex.catalog.annex_tables import ANNEX_TABLES
from pypemex.catalog.topics import TOPICS, topic_of
from pypemex.sources.pemex_bdi import BDI_TABLES
from pypemex.catalog.shcp import SHCP_PEMEX_SERIES, SHCP_SUBTOPIC
from pypemex.sources.shcp import SHCP_KEYS
from pypemex.validate.cell_coverage import ANNEX_CELL, BDI_CELL
from pypemex.validate.homologation_control import control_kind

TOPIC_COLUMNS = ("source", "topic", "cells", "previous", "verified", "no_control", "open", "homologated", "percent",
                 "verified_bdi", "verified_annex", "verified_sec", "verified_shcp")
_KINDS = ("bdi", "annex", "sec", "shcp")
_NEW_ANNEX_PREFIXES = tuple(f"{t.key}|" for t in ANNEX_TABLES)


def _control_status(controls: pd.DataFrame) -> dict[str, str]:
    """``{row_id: "verified:<kind>" | "no_control"}``: the kind is where the counterpart that reproduces the row sits."""
    kinds = controls["counterpart"] if "counterpart" in controls else [""] * len(controls)
    return {row: (f"verified:{control_kind(c) or 'bdi'}" if status == "verified" else "no_control")
            for row, status, c in zip(controls["row_id"], controls["status"], kinds)}


def _annex_status(mapped: pd.DataFrame, controls: pd.DataFrame) -> dict[tuple, str]:
    """``{(document, sheet, cell): "previous" | "verified" | "no_control"}`` for the cells a mapped annex row points at."""
    status = _control_status(controls)
    out: dict[tuple, str] = {}
    for concept, currency, unit, document, reference in zip(
            mapped["concept"], mapped["currency"].fillna(""), mapped["unit"].fillna(""), mapped["document"],
            mapped["page_or_table"]):
        match = ANNEX_CELL.match(reference)
        if not match:
            continue
        key = (document, int(match.group(1)), match.group(2))
        if concept.startswith(_NEW_ANNEX_PREFIXES):
            out[key] = status.get(f"annex|{concept}|{currency}|{unit}", "no_control")
        else:
            out.setdefault(key, "previous")
    return out


def _bdi_status(mapped: pd.DataFrame, table_of: pd.Series, controls: pd.DataFrame) -> dict[tuple, str]:
    """``{(table, line, year, value): status}`` for the cells a mapped BDI row points at."""
    status = _control_status(controls)
    out: dict[tuple, str] = {}
    for table, concept, reference, value in zip(table_of, mapped["concept"], mapped["page_or_table"], mapped["value"]):
        match = BDI_CELL.match(reference)
        if not match:
            continue
        line = int(match.group(2))
        out[(table, line, match.group(3), round(float(value), 6))] = (
            "previous" if table in BDI_TABLES else status.get(f"bdi|{concept}", "no_control"))
    return out


def topic_coverage(annex_cells: pd.DataFrame, annex_mapped: pd.DataFrame, bdi_raw: pd.DataFrame,
                   bdi_mapped: pd.DataFrame, controls: pd.DataFrame,
                   shcp: dict[str, tuple[str, int]] | None = None) -> pd.DataFrame:
    """One row per source (annexes, BDI, SHCP), topic and a total per source.

    ``annex_cells``: the figure cells of the annexes (``cell_coverage.annex_figure_cells``) with a ``title`` column;
    ``bdi_raw``: ``pemex_bdi_raw_cells()``; ``bdi_mapped``: the mapped BDI rows with a ``table``
    column; ``controls``: ``homologation_control.verify`` over every mapped row; ``shcp``: ``{key: (SUBTEMA, rows with a
    figure)}`` of the whole SHCP file (``extract.shcp.figure_rows_by_series``), or ``None`` to leave the SHCP out.
    """
    rows = []
    a_status = _annex_status(annex_mapped, controls)
    a = annex_cells.assign(
        topic=annex_cells["title"].map(topic_of),
        status=[a_status.get((d, int(s), c), "open")
                for d, s, c in zip(annex_cells["document"], annex_cells["sheet_number"], annex_cells["cell"])])
    b_status = _bdi_status(bdi_mapped, bdi_mapped["table"], controls)
    b = bdi_raw.assign(
        topic=bdi_raw["table_title"].map(topic_of),
        status=[b_status.get((c, int(line), p, round(float(v), 6)), "open")
                for c, line, p, v in zip(bdi_raw["table_code"], bdi_raw["line"], bdi_raw["period"], bdi_raw["value"])])
    for source, frame in ((("pemex_annexes", a), ("pemex_bdi", b))):
        counts = frame.groupby(["topic", "status"]).size().unstack(fill_value=0)
        order = [t for t in TOPICS if t in counts.index]
        for topic in order:
            rows.append(_row(source, topic, counts.loc[topic]))
        rows.append(_row(source, "(all)", counts.sum()))
    if shcp:
        rows += _shcp_rows(shcp, controls)
    return pd.DataFrame(rows, columns=list(TOPIC_COLUMNS))


def _shcp_rows(shcp: dict[str, tuple[str, int]], controls: pd.DataFrame) -> list[dict]:
    """The SHCP file by SUBTEMA: ``previous`` = the six series of F16, then the series of Pemex added in F28."""
    status = _control_status(controls)
    per_topic: dict[str, dict[str, int]] = {}
    for key, (subtema, count) in shcp.items():
        topic = SHCP_SUBTOPIC.get(subtema, subtema.lower())
        if key in SHCP_KEYS:
            state = "previous"
        elif key in SHCP_PEMEX_SERIES:
            state = status.get(f"shcp|{key}", "no_control")
        else:
            state = "open"
        bucket = per_topic.setdefault(topic, {})
        bucket[state] = bucket.get(state, 0) + count
    out = []
    for topic in sorted(per_topic):
        out.append(_row("shcp", topic, pd.Series(per_topic[topic], dtype="int64")))
    total = pd.Series({k: sum(b.get(k, 0) for b in per_topic.values()) for k in {s for b in per_topic.values() for s in b}}, dtype="int64")
    out.append(_row("shcp", "(all)", total))
    return out


def _row(source: str, topic: str, counts) -> dict:
    get = lambda name: int(counts.get(name, 0))   # noqa: E731
    by_kind = {kind: get(f"verified:{kind}") for kind in _KINDS}
    verified = get("verified") + sum(by_kind.values())
    cells = get("previous") + verified + get("no_control") + get("open")
    homologated = cells - get("open")
    return {"source": source, "topic": topic, "cells": cells, "previous": get("previous"), "verified": verified,
            "no_control": get("no_control"), "open": get("open"), "homologated": homologated,
            "percent": round(100.0 * homologated / cells, 2) if cells else 0.0,
            **{f"verified_{kind}": n for kind, n in by_kind.items()}}
