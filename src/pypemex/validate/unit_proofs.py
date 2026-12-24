"""F30: proofs for the unit of the rows that sit under a heading printing another unit than the table's line.

The raw layer gives a row without a unit of its own the unit line of its table. Some tables print, inside, headings such as
``Petroquímicos (Mt)`` or ``Hidrocarburos totales (Mbpced)`` and the rows under them. Two printed things then compete: the
table line and the heading. A row is moved to a unit only with one of these proofs; nothing else decides it:

* **sum**: the row belongs to a heading that is itself a row with a figure (``Petroquímicos (Mt)`` has a value) and the rows
  directly under it add up to that figure (to the rounding of the file) in at least 20 periods and in three fifths of the
  periods where both are printed. Parts that add up to a whole are in the unit of the whole. The unit of the whole is the one
  its own label prints, or the one proved for it in the same way.
* **twin**: another table prints the same series (same figures in at least 90 % of at least 8 common periods, at least 5 of them
  other than zero) with its unit printed in its own row, column or section heading, or in a heading that prints one unit only (the F29
  rule); a twin that only has the unit line of its table is not used: the line is the very thing in doubt, and for the petrochemicals it is wrong in a table that was checked).
  If the twins disagree, or disagree with the sum, there is no proof.
* **total**: the rows under a heading that prints no figure add up, in at least 20 periods and three fifths of those compared, to
  a row of the same table whose unit is printed in its own label or column (``Gas natural (MMpcd)`` is the sum of the rows of
  the memorandum under ``Gas natural(MMpcd)``).

A series with neither proof keeps the unit of the table line and is listed as ``to_confirm``. ``unit_proofs`` returns one
line per (table, heading path, row label); ``pinned_units`` is what ``normalize.proven_units`` stores.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from pypemex.normalize.printed_units import printed_unit, unit_key, unit_tokens

MIN_SUM_PERIODS = 20
MIN_SUM_SHARE = 0.6
SUM_ABSOLUTE = 0.5
SUM_RELATIVE = 0.005
TWIN_MIN_COMMON = 8
TWIN_MIN_NONZERO = 5
TWIN_SHARE = 0.9
TWIN_ABSOLUTE = 0.01
PROOF_COLUMNS = ("table", "section", "label", "cells", "table_unit", "heading_units", "sum", "twin", "status", "unit", "detail")


def _paths(raw: pd.DataFrame) -> pd.Series:
    return pd.Series([f"{s} > {label}" if s else label for s, label in zip(raw["section"], raw["original_label"])], index=raw.index)


def conflicting_cells(raw: pd.DataFrame) -> pd.DataFrame:
    """The cells that carry the unit of the table line (no unit of their own, no F29 correction) under a heading that
    prints a known unit other than the table's."""
    plain = [printed_unit(s, label, u, us) == u and us == "table"
             for s, label, u, us in zip(raw["section"], raw["original_label"], raw["unit"], raw["unit_source"])]
    heads = pd.Series([{unit_key(t) for t in unit_tokens(s.replace(" > ", " "))} for s in raw["section"]], index=raw.index)
    keep = [p and bool(h) and h != {unit_key(u)} for p, h, u in zip(plain, heads, raw["unit"])]
    return raw[keep]


def _sum_check(rows: pd.DataFrame, section: str) -> tuple[int, int, pd.Series]:
    """(periods compared, periods that add up, the parent row) for the rows directly under ``section``."""
    parent = rows[rows["path"] == section]
    if parent.empty:
        return 0, 0, parent
    whole = parent.groupby("period")["value"].first()
    parts = rows[rows["section"] == section].groupby("period")["value"].sum()
    both = pd.concat([whole.rename("whole"), parts.rename("parts")], axis=1).dropna()
    both = both[both["whole"].abs() > 1e-9]
    ok = (both["parts"] - both["whole"]).abs() <= np.maximum(SUM_ABSOLUTE, SUM_RELATIVE * both["whole"].abs())
    return len(both), int(ok.sum()), parent.iloc[0]


def _total_check(rows: pd.DataFrame, section: str, series_of: dict) -> set[str]:
    """Unit keys of the rows of the same table, with a unit printed in their own label or column, that the rows directly under
    ``section`` add up to (see the module text, "total")."""
    parts = rows[rows["section"] == section].groupby("period")["value"].sum()
    found = set()
    for line, group in rows[rows["unit_source"].isin(["label", "column"])].groupby("line"):
        other = series_of[(group["table_code"].iloc[0], line)]
        common = [p for p in parts.index if p in other and abs(other[p]) > 1e-9]
        if len(common) < MIN_SUM_PERIODS:
            continue
        ok = sum(abs(parts[p] - other[p]) <= max(SUM_ABSOLUTE, SUM_RELATIVE * abs(other[p])) for p in common)
        if ok >= MIN_SUM_PERIODS and ok / len(common) >= MIN_SUM_SHARE:
            found.add(unit_key(group["unit"].iloc[0]))
    return found


def unit_proofs(raw: pd.DataFrame) -> pd.DataFrame:
    """One line per series that sits under a conflicting heading: ``sum`` and ``twin`` are the unit keys each proof gives
    (empty when it gives none), ``status`` is ``corrected`` (the proved unit is not the table line), ``confirmed`` (it is)
    or ``to_confirm`` (no proof, or proofs that disagree) and ``unit`` the unit the homologated layer takes."""
    raw = raw.assign(path=_paths(raw))
    cands = conflicting_cells(raw)
    series = {k: dict(zip(g["period"], g["value"].astype(float).round(3))) for k, g in raw.groupby(["table_code", "line"])}
    meta = raw.drop_duplicates(["table_code", "line"]).set_index(["table_code", "line"])
    by_table = {code: g for code, g in raw.groupby("table_code")}
    resolved: dict[tuple[str, str, str], str] = {}
    out = []
    order = cands.assign(depth=cands["section"].str.count(" > ")).sort_values(["depth", "table_code", "section", "original_label"])
    for (code, section, label), group in order.groupby(["table_code", "section", "original_label"], sort=False):
        table_unit = group["unit"].iloc[0]
        heads = [t for t in unit_tokens(section.replace(" > ", " "))]
        # sum proof
        compared, matched, parent = _sum_check(by_table[code], section)
        sum_key = ""
        if compared and matched >= MIN_SUM_PERIODS and matched / compared >= MIN_SUM_SHARE:
            if parent["unit_source"] != "table":
                sum_key = unit_key(parent["unit"])
            else:
                sum_key = resolved.get((code, parent["section"], parent["original_label"]),
                                       "" if unit_tokens((parent["section"] or "").replace(" > ", " ")) else unit_key(parent["unit"]))
        # twin proof
        twin_keys: set[str] = set()
        twin_from: list[str] = []
        for line in sorted(set(group["line"])):
            mine = series[(code, line)]
            if sum(abs(v) > 0 for v in mine.values()) < TWIN_MIN_NONZERO:
                continue
            for (other, other_line), theirs in series.items():
                if other == code:
                    continue
                common = [p for p in mine if p in theirs]
                if len(common) < TWIN_MIN_COMMON or sum(abs(mine[p]) > 0 for p in common) < TWIN_MIN_NONZERO:
                    continue
                if sum(abs(mine[p] - theirs[p]) <= TWIN_ABSOLUTE for p in common) < TWIN_SHARE * len(common):
                    continue
                m = meta.loc[(other, other_line)]
                printed = printed_unit(m["section"], m["original_label"], m["unit"], m["unit_source"])
                if m["unit_source"] in ("table", "none") and printed == m["unit"]:
                    continue
                twin_keys.add(unit_key(printed))
                twin_from.append(f"{other}:{m['original_label']}")
        total_keys = set() if compared else _total_check(by_table[code], section, series)
        keys = ({sum_key} if sum_key else set()) | twin_keys | total_keys
        status, unit, detail = "to_confirm", table_unit, ""
        if len(keys) == 1:
            key = next(iter(keys))
            named = [t for t in heads if unit_key(t) == key]
            if key == unit_key(table_unit):
                status, unit = "confirmed", table_unit
            elif named:
                status, unit = "corrected", named[-1]
            else:
                detail = f"the proof gives {key}, which the table line and the headings do not print"
            if status != "to_confirm":
                resolved[(code, section, label)] = key
        elif len(keys) > 1:
            detail = f"proofs disagree: {sorted(keys)}"
        else:
            detail = (f"no proof: heading prints {sorted(set(heads))}, table line prints {table_unit}" +
                      (f"; the sum of the rows under the heading matches {matched} of {compared} periods" if compared else ""))
        out.append({"table": code, "section": section, "label": label, "cells": len(group), "table_unit": table_unit,
                    "heading_units": "+".join(dict.fromkeys(heads)), "sum": sum_key or "+".join(sorted(total_keys)), "twin": "+".join(sorted(twin_keys)),
                    "status": status, "unit": unit, "detail": detail or ("; ".join(twin_from[:3]) if twin_from else f"sum {matched}/{compared}")})
    return pd.DataFrame(out, columns=list(PROOF_COLUMNS))


def pinned_units(proofs: pd.DataFrame) -> dict[tuple[str, str, str | None], str]:
    """What ``normalize.proven_units`` stores: one entry per proved series (the unit the mapped layer takes)."""
    done = proofs[proofs["status"].isin(["corrected", "confirmed"])]
    return {(t, s, label): u for t, s, label, u in zip(done["table"], done["section"], done["label"], done["unit"])}
