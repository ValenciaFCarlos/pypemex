"""F30: the unit of every homologated cell against the unit the source prints for it.

One line per homologated cell: ``assigned`` (the unit of the mapped row, with its currency), ``printed`` (what the source
prints, as printed), ``where`` (the nearest place it is printed: the row, the column, a heading, the unit line of the table,
the sheet, the page, the fact, the line of the file) and ``verdict``:

* ``match``: the nearest printed unit is the assigned one (``reason`` says which place; a cell that sits under a heading that
  prints another unit matches when ``validate.unit_proofs`` proves the assigned one);
* ``mismatch``: the nearest printed unit is not the assigned one;
* ``undecidable``: nothing is printed to compare with, the mapped row has no unit, or two printed units compete and nothing proves
  which one the cell has (those BDI cells say so in ``page_or_table``, "unit to be confirmed").

The nearest place wins: a unit in the label of the row over the one in a heading over the one in the column header over the unit
line of the table. Nothing is converted. The rule is the same for every source; only what "printed" means differs (the BDI export,
the sheets of the annexes, the sign and the unit line of a page of the audited PDFs, the unit of an XBRL fact, the
``UNIDAD_DE_MEDIDA`` of a row of the SHCP file).
"""
from __future__ import annotations

import re

import pandas as pd

from pypemex.normalize.annex_units import assigned_key, printed_annex_levels
from pypemex.normalize.printed_units import PROVEN_UNITS, unit_key, unit_to_confirm, unit_tokens
from pypemex.validate.cell_coverage import ANNEX_CELL, BDI_CELL, STATEMENT_PAGE

AUDIT_COLUMNS = ("source", "table", "reference", "concept", "assigned", "printed", "where", "verdict", "reason")
_CELL_REF = re.compile(r"^([A-Z]+)(\d+)$")


def _row(source, table, reference, concept, assigned, printed, where, verdict, reason) -> dict:
    return dict(zip(AUDIT_COLUMNS, (source, table, reference, concept, assigned, printed, where, verdict, reason)))


def judge(assigned_key: str, printed: list[str], where: str, proved: bool = False, to_confirm: bool = False,
          farther: tuple[str, ...] = ()) -> tuple[str, str]:
    """``(verdict, reason)`` of one cell: ``printed`` are the unit keys printed at the nearest place (``where``), ``farther`` the
    keys printed at other places (a unit printed there makes a different nearest unit a competition, not a contradiction)."""
    keys = {p for p in printed if p}
    if assigned_key == "":
        return "undecidable", "the mapped row has no unit: the source prints none for the row and the unit line of the table is not applied to it"
    if to_confirm:
        return "undecidable", "a heading and the unit line print different units and nothing proves which one the row has"
    if not keys:
        return "undecidable", "no unit is printed for the cell"
    if assigned_key in keys and len(keys) == 1:
        return "match", f"printed in the {where}" if where != "carried" else "printed in a row above and carried down to this one"
    if assigned_key in keys and proved:
        return "match", f"printed in the {where} and proved against the others"
    if assigned_key in keys:
        return "undecidable", f"the {where} prints several units: {sorted(keys)}"
    if proved:
        return "match", "proved (sum or twin series), not the unit of the nearest heading"
    if assigned_key in farther or where == "carried":
        return "undecidable", f"the {where} prints {sorted(keys)} and nothing else decides" if where == "carried" else             f"the {where} prints {sorted(keys)} and another place prints the assigned unit"
    return "mismatch", f"the {where} prints {sorted(keys)}"


# ---- BDI --------------------------------------------------------------------------------------------------------------

def _bdi_printed(r) -> tuple[list[str], str]:
    """The unit(s) the export prints at the nearest place of one raw cell, and where."""
    label = unit_tokens(r.original_label)
    if r.unit_source == "column":
        return [r.unit], "column"
    if label or r.unit_source == "label":
        return [label[-1] if label else r.unit], "row"
    heads = unit_tokens(r.section.replace(" > ", " "))
    if heads and r.unit_source in ("table", "section"):
        return list(dict.fromkeys(heads)), "heading"
    if r.unit_source == "section":
        return [r.unit], "heading"
    if r.unit_source == "table":
        return [r.unit], "table line"
    return [], ""


def _proved(table: str, r, assigned_key: str) -> bool:
    """True when the unit assigned to the cell is the one proved for its series (``normalize.proven_units``)."""
    proved = PROVEN_UNITS.get((table, r.section, r.original_label)) or PROVEN_UNITS.get((table, r.section, None))
    return proved is not None and unit_key(proved) == assigned_key


def audit_bdi(raw: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """``raw``: ``pemex_bdi_raw_cells()``; ``mapped``: the rows of the mapped tables with a ``table`` column."""
    # a line of an export can hold several columns of figures for the same year (reserves): the value tells them apart
    cells = {(c, int(line), str(p), round(float(v), 6)): r for r, (c, line, p, v) in zip(
        raw.itertuples(index=False), zip(raw["table_code"], raw["line"], raw["period"], raw["value"]))}
    rows = []
    for table, reference, concept, unit, value in zip(mapped["table"], mapped["page_or_table"], mapped["concept"], mapped["unit"], mapped["value"]):
        match = BDI_CELL.match(reference)
        r = cells.get((table, int(match.group(2)), match.group(3), round(float(value), 6))) if match else None
        if r is None:
            rows.append(_row("pemex_bdi", table, reference, concept, unit, "", "", "undecidable", "the raw cell was not found"))
            continue
        printed, where = _bdi_printed(r)
        verdict, reason = judge(unit_key(unit), [unit_key(p) for p in printed], where, _proved(table, r, unit_key(unit)),
                                unit_to_confirm(r.section, r.original_label, r.unit_source, table))
        rows.append(_row("pemex_bdi", table, reference, concept, unit, "; ".join(printed), where, verdict, reason))
    return pd.DataFrame(rows, columns=list(AUDIT_COLUMNS))


def audit_bdi_raw(raw: pd.DataFrame, mapped_codes: set[str]) -> pd.DataFrame:
    """The raw cells of the tables that are NOT mapped (not homologated), apart. ``assigned`` is the unit of the raw layer, which
    keeps the unit line of the table by design (it enters the ``cell_id``)."""
    rows = []
    for r in raw[~raw["table_code"].isin(mapped_codes)].itertuples(index=False):
        printed, where = _bdi_printed(r)
        verdict, reason = judge(unit_key(r.unit), [unit_key(p) for p in printed], where, _proved(r.table_code, r, unit_key(r.unit)),
                                unit_to_confirm(r.section, r.original_label, r.unit_source, r.table_code))
        rows.append(_row("pemex_bdi_unmapped", r.table_code, f"line {r.line}, {r.period}", "", r.unit, "; ".join(printed), where, verdict, reason))
    return pd.DataFrame(rows, columns=list(AUDIT_COLUMNS))


# ---- annexes ----------------------------------------------------------------------------------------------------------

def audit_annexes(cells: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """``cells``: ``extract_annexes(...)[0]``; ``mapped``: ``normalize_annexes(cells, "all")``. A figure is judged against the unit
    printed over its column, in the label of its row or in a heading row above it (the most local first); a unit printed only in
    the title block of the sheet decides nothing. A ``ratio`` (two rows divided, no unit of its own) is judged only by its label."""
    grids: dict = {}
    for d, n, r, c, kind, v in zip(cells["document"], cells["sheet_number"], cells["row"], cells["column"], cells["cell_type"], cells["raw_value"]):
        # a figure is kept as an empty text: the row has figures, so it is no heading
        grids.setdefault((d, int(n)), {})[(int(r), int(c))] = str(v) if kind == "text" else ""
    rows = []
    for document, reference, concept, label, unit, currency in zip(
            mapped["document"], mapped["page_or_table"], mapped["concept"], mapped["original_label"], mapped["unit"], mapped["currency"]):
        match = ANNEX_CELL.match(reference)
        ref = _CELL_REF.match(match.group(2)) if match else None
        if ref is None:
            rows.append(_row("pemex_annexes", "", reference, concept, unit, "", "", "undecidable", "the cell was not found"))
            continue
        number, column, row = int(match.group(1)), 0, int(ref.group(2))
        for letter in ref.group(1):
            column = column * 26 + ord(letter) - 64
        levels = printed_annex_levels(grids.get((document, number), {}), row, column, label)
        if unit == "ratio":
            levels = [lv for lv in levels if lv[0] == "row"]
        where, printed = levels[0] if levels else ("", "")
        verdict, reason = judge(assigned_key(unit, currency), [printed] if printed else [], where, farther=tuple(k for _, k in levels[1:]))
        shown = f"{unit} {currency}" if not pd.isna(currency) and currency else unit
        rows.append(_row("pemex_annexes", f"sheet {number}", reference, concept, shown, printed, where, verdict, reason))
    frame = pd.DataFrame(rows, columns=list(AUDIT_COLUMNS))
    # a label that prints another unit than the concept's (a typo of one workbook) is settled when the same figure of the same
    # period is printed, with the assigned unit, in another workbook
    key = list(zip(mapped["concept"], mapped["period"], mapped["value"].astype(float).round(6)))
    agreed: dict[tuple, set[str]] = {}
    for k, doc, verdict in zip(key, mapped["document"], frame["verdict"]):
        if verdict == "match":
            agreed.setdefault(k, set()).add(doc)
    printed_with_unit: dict[str, set[str]] = {}
    for concept, doc, verdict, where in zip(mapped["concept"], mapped["document"], frame["verdict"], frame["where"]):
        if verdict == "match" and where in ("row", "column"):
            printed_with_unit.setdefault(concept, set()).add(doc)
    for i in frame.index[frame["verdict"] == "mismatch"]:
        doc, concept = mapped["document"].iloc[i], mapped["concept"].iloc[i]
        others = agreed.get(key[i], set()) - {doc}
        if others:
            frame.loc[i, ["verdict", "reason"]] = ["match", f"the same figure is printed with the assigned unit in {sorted(others)[0]}"]
        elif len(printed_with_unit.get(concept, set()) - {doc}) >= 3:
            frame.loc[i, ["verdict", "reason"]] = [
                "undecidable", f"the label of this workbook prints another unit than the {len(printed_with_unit[concept] - {doc})} other workbooks "
                               "print for the concept; the figure is not reprinted, so nothing proves which one is right"]
    return frame


# ---- audited statements (PDF), SEC, SHCP -----------------------------------------------------------------------------------

_SCALE = re.compile(r"(?i)(miles|millones) de (pesos|d[oó]lares)")
_ROW_CURRENCY = {"US$": "USD", "€": "EUR", "¥": "JPY", "£": "GBP"}
_CURRENCY_OF = {"pesos": "MXN", "dolares": "USD", "dólares": "USD"}
_BLOCK_CURRENCY = ((re.compile(r"(?i)^(?:total )?en d.lares"), "USD"), (re.compile(r"(?i)^(?:total )?en euros"), "EUR"),
                   (re.compile(r"(?i)^(?:total )?en yenes"), "JPY"), (re.compile(r"(?i)^(?:total )?en libras"), "GBP"))


def _scale_of(text: str) -> str:
    found = _SCALE.search(text or "")
    if not found:
        return ""
    return f"{'thousands' if found.group(1).lower() == 'miles' else 'millions'}|{_CURRENCY_OF[found.group(2).lower()]}"


def audit_statements(raw: pd.DataFrame, mapped: pd.DataFrame, page_text=None) -> pd.DataFrame:
    """The unit of a mapped statement row against what the PDF prints: the currency sign in the row of the figure (the foreign
    currency columns of the debt note print ``US$``, ``€``, ``¥`` just left of the figure, or open a block "En dólares estadounidenses",
    "En euros", in the scale of the page), else the unit
    line over the figures, else the text of the page (``page_text(document, page)``: "Cifras expresadas en miles de pesos")."""
    by_value: dict[tuple, tuple] = {}
    signs: dict[tuple, set[str]] = {}
    blocks: dict[tuple, list[tuple[int, str]]] = {}
    for d, p, t, r, c, v, u, text, header in zip(raw["document"], raw["page"], raw["table"], raw["row"], raw["column"], raw["value"],
                                                 raw["unit"], raw["original_text"], raw["header"]):
        if pd.notna(v):
            by_value.setdefault((d, int(p), round(float(v), 6)), (int(t), int(r), int(c), u, str(header)))
        sign = str(text).strip()
        if sign in _ROW_CURRENCY:
            signs.setdefault((d, int(p), int(t), int(r), int(c)), set()).add(_ROW_CURRENCY[sign])
        if int(c) == 1:
            for pattern, code in _BLOCK_CURRENCY:
                if pattern.match(sign):
                    blocks.setdefault((d, int(p), int(t)), []).append((int(r), code))
    rows = []
    for document, reference, concept, value, unit, currency in zip(mapped["document"], mapped["page_or_table"], mapped["concept"],
                                                                   mapped["value"], mapped["unit"], mapped["currency"]):
        page = int(STATEMENT_PAGE.match(reference).group(1))
        table, row, column, text, header = by_value.get((document, page, round(float(value), 6)), (0, 0, 0, "", ""))
        scale = _scale_of(text)
        where, shown = ("unit line" if scale else ""), text
        if not scale and page_text is not None:
            scale = _scale_of(page_text(document, page))
            where, shown = ("page text" if scale else ""), ("page text" if scale else "")
        printed = scale
        row_currency = signs.get((document, page, table, row, column - 1), set())   # the sign is printed just left of its figure
        if scale and len(row_currency) == 1:
            printed, where = f"{scale.split('|')[0]}|{next(iter(row_currency))}", "row"
            shown = f"{text} / {next(iter(row_currency))} printed in the row"
        elif scale and re.match(r"(?i)^(u\.s\.|us)\$", text.strip()):   # the sign is part of the cell: "U.S.$ 59,990,007"
            printed, where, shown = f"{scale.split('|')[0]}|USD", "row", f"{text} (U.S.$ printed in the cell)"
        elif scale and "extranjera" in header.lower():
            above = [code for r, code in blocks.get((document, page, table), []) if r <= row]
            if above:   # the foreign-currency column of a block that opens with "En dólares estadounidenses", "En euros"...
                printed, where = f"{scale.split('|')[0]}|{above[-1]}", "block heading"
                shown = f"{text} / {above[-1]} printed in the heading of the block"
        verdict, reason = judge(f"{unit}|{currency}", [printed] if printed else [], where)
        rows.append(_row("pemex_statements", f"page {page}", reference, concept, f"{unit} {currency}", shown, where, verdict, reason))
    return pd.DataFrame(rows, columns=list(AUDIT_COLUMNS))


def audit_sec(facts: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """A mapped 20-F row has the currency of the XBRL unit of the fact it comes from (``units`` = whole units)."""
    by_fact: dict[tuple[str, float], set[str]] = {}
    for tag, taxonomy, value, unit in zip(facts["tag"], facts["taxonomy"], facts["val"], facts["unit"]):
        by_fact.setdefault((f"{taxonomy}:{tag}", float(value)), set()).add(unit)
    rows = []
    for reference, concept, value, unit, currency in zip(mapped["page_or_table"], mapped["concept"], mapped["value"], mapped["unit"], mapped["currency"]):
        found = by_fact.get((reference.split(" ")[-1], float(value)), set())
        verdict, reason = judge(str(currency), sorted(found), "fact") if found else ("undecidable", "the fact was not found")
        if verdict == "match" and unit != "units":
            verdict, reason = "mismatch", f"the XBRL unit is a currency in whole units, the row says {unit}"
        rows.append(_row("sec", reference.split(" ")[0], reference, concept, f"{unit} {currency}", "; ".join(sorted(found)), "fact", verdict, reason))
    return pd.DataFrame(rows, columns=list(AUDIT_COLUMNS))


def audit_shcp(mapped: pd.DataFrame, printed_by_line: dict[int, str]) -> pd.DataFrame:
    """A mapped SHCP row against the ``UNIDAD_DE_MEDIDA`` of the line of the file it comes from (``printed_by_line``)."""
    rows = []
    for reference, concept, unit in zip(mapped["page_or_table"], mapped["concept"], mapped["unit"]):
        line = int(re.match(r"^line (\d+)", reference).group(1))
        text = printed_by_line.get(line, "")
        verdict, reason = judge(unit_key(unit), [unit_key(text)] if text else [], "line of the file")
        rows.append(_row("shcp", concept.split("|")[-1], reference, concept, unit, text, "line of the file", verdict, reason))
    return pd.DataFrame(rows, columns=list(AUDIT_COLUMNS))


def shcp_printed_units(path, mapped: pd.DataFrame) -> dict[int, str]:
    """``{line: UNIDAD_DE_MEDIDA}`` of the lines of the SHCP file the mapped rows come from, read from the file itself; a line whose
    ``CLAVE_DE_CONCEPTO`` is not the key of the row maps to ``""`` (so it is not judged against a wrong line)."""
    import csv

    wanted = {int(re.match(r"^line (\d+)", ref).group(1)): concept.split("|")[-1] for ref, concept in zip(mapped["page_or_table"], mapped["concept"])}
    found: dict[int, str] = {}
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        next(reader)
        for number, row in enumerate(reader, start=2):
            if number in wanted:
                found[number] = row[10] if row[2] == wanted[number] else ""
    return found


def summary(audit: pd.DataFrame) -> pd.DataFrame:
    """Cells per source and verdict (``match``, ``mismatch``, ``undecidable``) and the share that matches."""
    counts = audit.groupby(["source", "verdict"]).size().unstack(fill_value=0)
    for column in ("match", "mismatch", "undecidable"):
        if column not in counts:
            counts[column] = 0
    counts = counts[["match", "mismatch", "undecidable"]]
    counts["cells"] = counts.sum(axis=1)
    counts["percent_match"] = (100 * counts["match"] / counts["cells"]).round(2)
    return counts.reset_index()
