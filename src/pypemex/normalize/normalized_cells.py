"""Normalized layer (F24): every cell with a figure of the raw layers gets an identifier made by a rule, not by a name.

The rule (see docs/normalized_layer.md): ``cell_id = "<source>:" + the first 20 hex digits of SHA-256 over``
``(RULE, source, document or table, table, section, original row label, original column path, period, unit)``, fields
joined by U+001F, each with its whitespace collapsed (case, accents and footnote marks are kept as published). No
label is interpreted, no concept is assigned, nothing is summed. Two cells that would get the same identifier from the
same fields (a label repeated under the same heading and column) are *tied*: the position in the source (sheet and cell,
CSV line, page-table-row-column) is added to the fields of the tied cells only and they are flagged ``ambiguous``.

The curated concept of a cell that a mapper already homologates is linked, never replaced (``concept``, ``homologated``).
"""
from __future__ import annotations

import hashlib
import re
import unicodedata

import pandas as pd

from pypemex.validate.cell_coverage import ANNEX_CELL, BDI_CELL, STATEMENT_PAGE, annex_figure_cells

RULE = "pm-cell-v1"
ID_DIGITS = 20
SEP = "\x1f"
NORMALIZED_COLUMNS = (
    "cell_id", "source", "document", "table", "table_title", "section", "row_label", "column_path", "period", "unit",
    "unit_source", "currency", "value", "table_slot", "column_slot", "location", "ambiguous", "concept", "homologated",
)

_YEAR = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_PAREN = re.compile(r"\(([^()]+)\)")
_UNIT_LIKE = re.compile(
    r"^(?:(?:MXN|USD|US\$|EUR)\b.*|%|M{1,2}(?:bd|bpced|pcd|mpcd|bpce)\b|(?:Mb|MMb|MMpc|Mpc|bpc)\w*|\w+¢?/\w+"
    r"|(?:miles|millones)\b.*|.*millones.*|pesos\b.*|d[oó]lares\b.*)$", re.I)
_CURRENCY = (("MXN", re.compile(r"MXN|pesos", re.I)), ("USD", re.compile(r"USD|US\$|d[oó]lares|U\.S\.|E\.U\.A", re.I)),
             ("EUR", re.compile(r"EUR|euros", re.I)), ("JPY", re.compile(r"yenes|JPY", re.I)),
             ("GBP", re.compile(r"libras\s+esterlinas|GBP", re.I)))


def clean(text) -> str:
    """The text as published with its whitespace collapsed (case, accents and footnote marks kept)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(text))).strip()


def digest(fields: list[str]) -> str:
    joined = SEP.join([RULE, *[clean(f) for f in fields]])
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:ID_DIGITS]


def years_in(text: str) -> str:
    """The distinct years (1900-2099) a header prints, in order, joined by '/'."""
    return "/".join(dict.fromkeys(_YEAR.findall(text)))


def unit_in(text: str) -> str:
    """The unit a label prints: the last parenthesis that reads as a unit (``(Mbd)``), or the whole text if it is one."""
    for group in reversed(_PAREN.findall(text)):
        if _UNIT_LIKE.match(group.strip()):
            return group.strip()
    stripped = text.strip()
    return stripped if stripped and _UNIT_LIKE.match(stripped) and not stripped.isdigit() else ""


def currency_of(*texts: str) -> str:
    """MXN, USD, EUR, JPY or GBP when the first text that names a currency does; '' otherwise."""
    for text in texts:
        for code, pattern in _CURRENCY:
            if pattern.search(text):
                return code
    return ""


def _assemble(rows: list[dict], source: str) -> pd.DataFrame:
    """Give every row its identifier: by the fields, plus the position for the tied ones."""
    frame = pd.DataFrame(rows, columns=[c for c in NORMALIZED_COLUMNS if c not in ("cell_id",)] + ["_key"])
    for slot in ("table_slot", "column_slot"):
        frame[slot] = frame[slot].fillna(1).astype(int)
    base = [digest(key) for key in frame["_key"]]
    counts = pd.Series(base).value_counts()
    tied = [counts[b] > 1 for b in base]
    ids = [digest([*key, "@", loc]) if t else b for key, loc, b, t in zip(frame["_key"], frame["location"], base, tied)]
    frame["ambiguous"] = tied
    frame["concept"] = frame["concept"].astype("string")   # missing (<NA>) when no mapper homologates the cell
    frame.insert(0, "cell_id", [f"{source}:{i}" for i in ids])
    return frame.drop(columns="_key")[list(NORMALIZED_COLUMNS)]


def _concept_text(concepts) -> str:
    return "; ".join(sorted(set(concepts)))


def annexes_normalized(cells: pd.DataFrame, tables: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """``cells``: ``extract_annexes(...)[0]``; ``tables``: ``find_tables``; ``mapped``: ``normalize_annexes(cells, "all")``."""
    titles = {(d, int(n)): t for d, n, t in zip(tables["document"], tables["sheet_number"], tables["title"])}
    title_cells = {(d, int(n)): c for d, n, c in zip(tables["document"], tables["sheet_number"], tables["title_cell"])}
    concepts: dict[tuple, list[str]] = {}
    for document, reference, concept in zip(mapped["document"], mapped["page_or_table"], mapped["concept"]):
        match = ANNEX_CELL.match(reference)
        if match:
            concepts.setdefault((document, int(match.group(1)), match.group(2)), []).append(concept)
    figures = {(d, int(n)): g for (d, n), g in annex_figure_cells(cells).groupby(["document", "sheet_number"], sort=True)}
    rows: list[dict] = []
    seen: dict[tuple, int] = {}   # sheets of one workbook that print the same title: 1 for the first, 2 for the next...
    for (document, number), sheet in cells.groupby(["document", "sheet_number"], sort=True):
        number = int(number)
        sheet_figures = figures.get((document, number))
        if sheet_figures is None:
            continue
        title, title_cell = titles.get((document, number), ""), title_cells.get((document, number), "")
        slot = seen[(document, title)] = seen.get((document, title), 0) + 1
        rows += _annex_sheet(document, number, sheet, sheet_figures, title, title_cell, concepts, slot)
    return _assemble(rows, "pemex_annexes")


def _annex_sheet(document, number, sheet, figures, title, title_cell, concepts, table_slot) -> list[dict]:
    first_figure = int(figures["row"].min())
    labels: dict[int, list[str]] = {}
    texts_by_row: dict[int, list[tuple[int, str]]] = {}
    beyond: set[int] = set()        # rows with any cell in a data column (3 and further)
    for r, c, kind, raw, cell in zip(sheet["row"], sheet["column"], sheet["cell_type"], sheet["raw_value"], sheet["cell"]):
        r, c = int(r), int(c)
        if c <= 2 and kind == "text":
            labels.setdefault(r, []).append(clean(raw))
        if c > 2:
            beyond.add(r)
            if cell != title_cell:
                header = kind == "text" or (kind == "number" and _is_year_header(raw, r))
                if header:
                    texts_by_row.setdefault(r, []).append((c, clean(_header_text(raw, kind))))
    figure_rows = set(int(r) for r in figures["row"])
    header_end = max([r for r in beyond if r < first_figure], default=0)
    last_column = int(sheet["column"].max())
    column_path, column_slot = _column_paths({r: v for r, v in texts_by_row.items() if r <= header_end}, last_column)
    zone_units = {u for r in range(1, first_figure) for u in
                  (unit_in(t) for t in labels.get(r, []) + [t for _, t in texts_by_row.get(r, [])]) if u}
    sheet_unit = next(iter(zone_units)) if len(zone_units) == 1 else ""
    headings = {r: " | ".join(v) for r, v in labels.items() if r > header_end and r not in beyond}
    heading_rows = sorted(headings)
    rows = []
    for r, c, raw, cell in zip(figures["row"], figures["column"], figures["raw_value"], figures["cell"]):
        r, c = int(r), int(c)
        label = " | ".join(labels.get(r, []))
        heading = ""
        for h in reversed(heading_rows):
            if h < r:
                heading = headings[h]
                break
        path, slot = column_path.get(c, []), column_slot.get(c, 1)
        unit, source = unit_in(label), "label"
        if not unit:
            unit, source = next((u for u in (unit_in(t) for t in reversed(path)) if u), ""), "column"
        if not unit:
            unit, source = unit_in(heading), "section"
        if not unit and sheet_unit:
            unit, source = sheet_unit, "sheet"
        if not unit:
            source = "none"
        header_text = " | ".join(path)
        period = years_in(header_text)
        rows.append({
            "source": "pemex_annexes", "document": document, "table": title, "table_title": title, "section": heading,
            "row_label": label, "column_path": header_text, "period": period, "unit": unit, "unit_source": source,
            "currency": currency_of(unit, header_text), "value": float(raw),
            "table_slot": table_slot, "column_slot": slot, "location": f"sheet {number} | {cell}", "ambiguous": False,
            "concept": _concept_text(concepts.get((document, number, cell), [])) or None,
            "homologated": (document, number, cell) in concepts,
            "_key": [document, title, table_slot, heading, label, header_text, slot, period, unit, currency_of(unit, header_text)],
        })
    return rows


def _is_year_header(raw: str, row: int) -> bool:
    value = float(raw)
    return row <= 14 and value == round(value) and 1990 <= value <= 2100


def _header_text(raw: str, kind: str) -> str:
    return str(int(float(raw))) if kind == "number" else raw


def _column_paths(by_row: dict[int, list[tuple[int, str]]], last_column: int) -> tuple[dict[int, list[str]], dict[int, int]]:
    """The header texts over each column, top to bottom, and the slot of the column under its innermost header.

    A header covers its column and the columns to its right up to the next header of the same row (a printed band such as
    'Del 1 de enero al 31 de diciembre', or a merged 'Variación' over a percentage and an amount, spans its columns). The
    slot is the 1-based position of the column inside that innermost header: it tells apart two columns under one header.
    """
    paths: dict[int, list[str]] = {}
    slots: dict[int, int] = {}
    for r in sorted(by_row):
        entries = sorted(by_row[r])
        for k, (c, text) in enumerate(entries):
            end = entries[k + 1][0] - 1 if k + 1 < len(entries) else last_column
            for column in range(c, end + 1):
                paths.setdefault(column, []).append(text)
                slots[column] = column - c + 1
    return paths, slots


def bdi_normalized(raw: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """``raw``: ``pemex_bdi_raw_cells()``; ``mapped``: the concatenated ``pemex_bdi_table`` frames of the mapped codes."""
    concepts: dict[tuple, list[str]] = {}
    for reference, value, concept in zip(mapped["page_or_table"], mapped["value"], mapped["concept"]):
        match = BDI_CELL.match(reference)
        if match:
            concepts.setdefault((match.group(1), int(match.group(2)), match.group(3), round(float(value), 6)), []).append(concept)
    rows = []
    for code, title, section, label, column, period, value, unit, unit_source, document, line in zip(
            raw["table_code"], raw["table_title"], raw["section"], raw["original_label"], raw["column_label"], raw["period"],
            raw["value"], raw["unit"], raw["unit_source"], raw["document"], raw["line"]):
        found = concepts.get((code, int(line), period, round(float(value), 6)), [])
        currency = currency_of(unit)
        rows.append({
            "source": "pemex_bdi", "document": document, "table": code, "table_title": title, "section": section,
            "row_label": label, "column_path": column, "period": period, "unit": unit, "unit_source": unit_source,
            "currency": currency, "value": float(value), "location": f"line {int(line)} | column {column} | period {period}",
            "ambiguous": False, "concept": _concept_text(found) or None, "homologated": bool(found),
            "_key": [code, section, label, column, period, unit, currency],
        })
    return _assemble(rows, "pemex_bdi")


def statements_normalized(raw: pd.DataFrame, mapped: pd.DataFrame) -> pd.DataFrame:
    """``raw``: ``pemex_statements_raw_cells()``; ``mapped``: the rows of the PDF mappers (tables and horizon)."""
    concepts: dict[tuple, list[str]] = {}
    for document, reference, value, concept in zip(mapped["document"], mapped["page_or_table"], mapped["value"],
                                                   mapped["concept"]):
        concepts.setdefault((document, int(STATEMENT_PAGE.match(reference).group(1)), round(float(value), 6)), []).append(concept)
    rows: list[dict] = []
    taken: set[tuple] = set()
    for (document, page, table), group in raw.groupby(["document", "page", "table"], sort=True):
        by_row: dict[int, list] = {}
        for r, c, text, fig, val in zip(group["row"], group["column"], group["original_text"], group["figure"], group["value"]):
            by_row.setdefault(int(r), []).append((int(c), clean(text), bool(fig), val))
        headings = {r: v[0][1] for r, v in by_row.items() if len(v) == 1 and not v[0][2] and pd.isna(v[0][3])}
        heading_rows = sorted(headings)
        cells = group[group["figure"] & group["value"].notna()]
        for r, c, header, value, unit, unit_source in zip(cells["row"], cells["column"], cells["header"], cells["value"],
                                                          cells["unit"], cells["unit_source"]):
            r, c = int(r), int(c)
            label = next((t for col, t, fig, val in sorted(by_row[r]) if col < c and not fig and pd.isna(val)), "")
            heading = next((headings[h] for h in reversed(heading_rows) if h < r), "")
            key = (document, int(page), round(float(value), 6))
            found = concepts.get(key, []) if key not in taken else []
            if found:
                taken.add(key)   # the coverage rule: a (document, page, value) homologates the first cell on the page
            header = clean(header)
            currency = currency_of(unit)
            rows.append({
                "source": "pemex_statements", "document": document, "table": f"page {int(page)} table {int(table)}",
                "table_title": "", "section": heading, "row_label": label, "column_path": header, "period": years_in(header),
                "unit": unit, "unit_source": unit_source or "none", "currency": currency, "value": float(value),
                "column_slot": c, "location": f"page {int(page)} | table {int(table)} | row {r} | column {c}", "ambiguous": False,
                "concept": _concept_text(found) or None, "homologated": bool(found),
                "_key": [document, f"page {int(page)} table {int(table)}", heading, label, header, c, years_in(header), unit, currency],
            })
    return _assemble(rows, "pemex_statements")
