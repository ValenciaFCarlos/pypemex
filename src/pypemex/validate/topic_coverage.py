"""F27: coverage by cells, per source and topic, with the new concepts split by control.

Same cells and same notion of *homologated* as ``cell_coverage`` (a cell counts once, however many concepts take it).
Each homologated cell is one of:

* ``previous``: taken by a concept that existed before F27 (the curated concepts and the eight BDI tables, each with
  its tests in ``docs/control_figures.md``);
* ``verified``: taken by a concept added in F27 whose series is reproduced by another published table or by the 20-F
  (``validate.homologation_control``);
* ``no_control``: taken by a concept added in F27 with no published figure to compare with. It is homologated (it has
  a concept, a unit and a period as printed) and it is **not** counted as verified.
"""
from __future__ import annotations

import pandas as pd

from pypemex.catalog.annex_tables import ANNEX_TABLES
from pypemex.catalog.topics import TOPICS, topic_of
from pypemex.sources.pemex_bdi import BDI_TABLES
from pypemex.validate.cell_coverage import ANNEX_CELL, BDI_CELL

TOPIC_COLUMNS = ("source", "topic", "cells", "previous", "verified", "no_control", "open", "homologated", "percent")
_NEW_ANNEX_PREFIXES = tuple(f"{t.key}|" for t in ANNEX_TABLES)


def _annex_status(mapped: pd.DataFrame, controls: pd.DataFrame) -> dict[tuple, str]:
    """``{(document, sheet, cell): "previous" | "verified" | "no_control"}`` for the cells a mapped annex row points at."""
    status = dict(zip(controls["row_id"], controls["status"]))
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
    status = dict(zip(controls["row_id"], controls["status"]))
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
                   bdi_mapped: pd.DataFrame, controls: pd.DataFrame) -> pd.DataFrame:
    """One row per source (annexes, BDI), topic and a total per source.

    ``annex_cells``: the figure cells of the annexes (``cell_coverage.annex_figure_cells``) with a ``title`` column;
    ``bdi_raw``: ``pemex_bdi_raw_cells()``; ``bdi_mapped``: the mapped BDI rows with a ``table``
    column; ``controls``: ``homologation_control.verify`` over every mapped row.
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
    for source, frame in (("pemex_annexes", a), ("pemex_bdi", b)):
        counts = frame.groupby(["topic", "status"]).size().unstack(fill_value=0)
        for column in ("previous", "verified", "no_control", "open"):
            if column not in counts:
                counts[column] = 0
        order = [t for t in TOPICS if t in counts.index]
        for topic in order:
            rows.append(_row(source, topic, counts.loc[topic]))
        rows.append(_row(source, "(all)", counts.sum()))
    return pd.DataFrame(rows, columns=list(TOPIC_COLUMNS))


def _row(source: str, topic: str, counts) -> dict:
    cells = int(counts[["previous", "verified", "no_control", "open"]].sum())
    homologated = cells - int(counts["open"])
    return {"source": source, "topic": topic, "cells": cells, "previous": int(counts["previous"]),
            "verified": int(counts["verified"]), "no_control": int(counts["no_control"]), "open": int(counts["open"]),
            "homologated": homologated, "percent": round(100.0 * homologated / cells, 2) if cells else 0.0}
