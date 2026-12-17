"""Raw layer for SEC EDGAR companyfacts: one row per fact, nothing filtered."""
from __future__ import annotations

import pandas as pd

EDGAR_RAW_COLUMN_DTYPES = {
    "taxonomy": "string",
    "tag": "string",
    "unit": "string",
    "val": "float64",
    "start": "string",
    "end": "string",
    "accn": "string",
    "form": "string",
    "fy": "Int64",
    "fp": "string",
    "filed": "string",
    "frame": "string",
}
EDGAR_RAW_COLUMNS = tuple(EDGAR_RAW_COLUMN_DTYPES)


def extract_facts(companyfacts: dict) -> pd.DataFrame:
    """Flatten a companyfacts document into one row per fact, in every taxonomy.

    Nothing is filtered by the catalog. ``start`` is missing for balances
    (facts at a point in time) and ``frame`` only exists on some facts.
    """
    rows = []
    for taxonomy, tags in companyfacts.get("facts", {}).items():
        for tag, entry in tags.items():
            for unit, facts in entry.get("units", {}).items():
                for fact in facts:
                    rows.append(
                        {
                            "taxonomy": taxonomy,
                            "tag": tag,
                            "unit": unit,
                            "val": fact.get("val"),
                            "start": fact.get("start"),
                            "end": fact.get("end"),
                            "accn": fact.get("accn"),
                            "form": fact.get("form"),
                            "fy": fact.get("fy"),
                            "fp": fact.get("fp"),
                            "filed": fact.get("filed"),
                            "frame": fact.get("frame"),
                        }
                    )
    frame = pd.DataFrame(rows, columns=list(EDGAR_RAW_COLUMNS))
    return frame.astype(EDGAR_RAW_COLUMN_DTYPES)
