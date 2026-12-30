"""Raw layer for the Pemex annexes: one row per cell with a value, nothing dropped.

Every sheet of every workbook is read. What cannot be read is not hidden: it is
recorded, with the reason, in the sheets table. Tables are located by CONTENT
(their title), never by sheet number, because the numbers change between years.
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd

ANNEX_RAW_COLUMN_DTYPES = {
    "document": "string",       # workbook file name
    "sheet_number": "Int64",    # 1-based position in the workbook
    "sheet_name": "string",
    "row": "Int64",             # 1-based
    "column": "Int64",          # 1-based
    "cell": "string",           # A1 notation
    "cell_type": "string",      # text, number, date, boolean or error
    "raw_value": "string",      # as stored; numbers with full precision
}
ANNEX_RAW_COLUMNS = tuple(ANNEX_RAW_COLUMN_DTYPES)

ANNEX_SHEET_COLUMN_DTYPES = {
    "document": "string",
    "sheet_number": "Int64",
    "sheet_name": "string",
    "visibility": "Int64",      # 0 visible, 1 hidden, 2 very hidden
    "rows": "Int64",
    "columns": "Int64",
    "cells_with_value": "Int64",
    "read": "bool",
    "reason": "string",         # why it was not read; empty when read
}
ANNEX_SHEET_COLUMNS = tuple(ANNEX_SHEET_COLUMN_DTYPES)

ANNEX_TABLE_COLUMN_DTYPES = {
    "document": "string",
    "sheet_number": "Int64",
    "sheet_name": "string",
    "range": "string",          # A1:K89, the cells with a value
    "title": "string",          # detected title, footnote mark removed
    "title_cell": "string",
    "kind": "string",           # "table" or "index"
}
ANNEX_TABLE_COLUMNS = tuple(ANNEX_TABLE_COLUMN_DTYPES)

_SKIP_TITLES = {"indice", "pemex", "index"}
_FOOTNOTE = re.compile(r"\s*\(\d+\)\s*$")
_TITLE_ROWS = 7     # the title sits in the first rows
_TITLE_COLUMNS = 4  # ... and in the first columns

_CELL_TYPES = {1: "text", 2: "number", 3: "date", 4: "boolean", 5: "error"}


def normalize_text(text: str) -> str:
    """Lower case, no accents, single spaces, no trailing footnote mark ``(1)``."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return _FOOTNOTE.sub("", re.sub(r"\s+", " ", plain).strip()).lower()


def column_letters(column: int) -> str:
    """1 -> A, 27 -> AA."""
    letters = ""
    while column > 0:
        column, rest = divmod(column - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def cell_name(row: int, column: int) -> str:
    return f"{column_letters(column)}{row}"


def _frame(rows: list[dict], dtypes: dict[str, str]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=list(dtypes)).astype(dtypes)


def _sheet_row(document, number, name, visibility, nrows, ncols, cells, read, reason) -> dict:
    return {
        "document": document, "sheet_number": number, "sheet_name": name,
        "visibility": visibility, "rows": nrows, "columns": ncols,
        "cells_with_value": cells, "read": read, "reason": reason,
    }


def _unreadable(document: str, reason: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    return _frame([], ANNEX_RAW_COLUMN_DTYPES), _frame(
        [_sheet_row(document, None, None, None, None, None, 0, False, reason)],
        ANNEX_SHEET_COLUMN_DTYPES,
    )


def read_workbook(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read EVERY sheet of a workbook: ``(cells, sheets)``.

    The reader is chosen by the file signature (a ZIP container is read with
    openpyxl, anything else with xlrd), so a workbook published under the wrong
    extension (Anexo_1T16.xls is an xlsx) is read all the same. ``cells`` has one row per cell with a value (book, sheet name and
    number, row, column, raw value). ``sheets`` has one row per sheet with what
    was read, or the reason it could not be. A workbook that cannot be opened
    gives no cells and a single ``sheets`` row with the reason.
    """
    path = Path(path)
    try:
        with open(path, "rb") as handle:
            zipped = handle.read(2) == b"PK"
    except OSError:
        zipped = path.suffix.lower() == ".xlsx"  # unreadable: the reader below reports why
    return _read_xlsx(path) if zipped else _read_xls(path)


def _cell_row(document, number, name, r, c, cell_type, raw) -> dict:
    return {
        "document": document, "sheet_number": number, "sheet_name": name,
        "row": r, "column": c, "cell": cell_name(r, c),
        "cell_type": cell_type, "raw_value": raw,
    }


def _read_xls(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    import xlrd

    document = path.name
    try:
        book = xlrd.open_workbook(str(path))
    except Exception as error:  # xlrd raises XLRDError, struct.error, OSError...
        return _unreadable(document, f"could not open the workbook: {type(error).__name__}: {error}")

    cells: list[dict] = []
    sheets: list[dict] = []
    for number, sheet in enumerate(book.sheets(), start=1):
        count = 0
        try:
            for r in range(sheet.nrows):
                for c in range(sheet.ncols):
                    ctype = sheet.cell_type(r, c)
                    if ctype not in _CELL_TYPES:
                        continue  # empty or blank: no value
                    value = sheet.cell_value(r, c)
                    if ctype == 1:
                        if value == "":
                            continue
                        raw = value
                    elif ctype == 5:
                        raw = xlrd.error_text_from_code.get(value, str(value))
                    elif ctype == 4:
                        raw = str(bool(value))
                    else:
                        raw = repr(float(value))
                    cells.append(_cell_row(document, number, sheet.name, r + 1, c + 1,
                                           _CELL_TYPES[ctype], raw))
                    count += 1
            sheets.append(_sheet_row(document, number, sheet.name, sheet.visibility,
                                     sheet.nrows, sheet.ncols, count, True, ""))
        except Exception as error:
            sheets.append(_sheet_row(document, number, sheet.name, sheet.visibility,
                                     sheet.nrows, sheet.ncols, count, False,
                                     f"{type(error).__name__}: {error}"))
    return _frame(cells, ANNEX_RAW_COLUMN_DTYPES), _frame(sheets, ANNEX_SHEET_COLUMN_DTYPES)


_XLSX_VISIBILITY = {"visible": 0, "hidden": 1, "veryHidden": 2}


def _read_xlsx(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Same output as ``_read_xls``; cached values of formulas are read, not the formulas."""
    import datetime

    import openpyxl
    from openpyxl.utils.datetime import to_excel

    document = path.name
    try:
        with open(path, "rb") as handle:  # a file object: openpyxl refuses a ".xls" name
            book = openpyxl.load_workbook(handle, data_only=True)
    except Exception as error:  # BadZipFile, InvalidFileException, OSError...
        return _unreadable(document, f"could not open the workbook: {type(error).__name__}: {error}")

    cells: list[dict] = []
    sheets: list[dict] = []
    try:
        for number, sheet in enumerate(book.worksheets, start=1):
            count = 0
            visibility = _XLSX_VISIBILITY.get(sheet.sheet_state, 0)
            try:
                for row in sheet.iter_rows():
                    for cell in row:
                        value = cell.value
                        if value is None:
                            continue
                        if cell.data_type == "e":
                            ctype, raw = "error", str(value)
                        elif isinstance(value, bool):
                            ctype, raw = "boolean", str(value)
                        elif isinstance(value, (int, float)):
                            ctype, raw = "number", repr(float(value))
                        elif isinstance(value, (datetime.datetime, datetime.date, datetime.time)):
                            ctype, raw = "date", repr(float(to_excel(value)))
                        else:
                            ctype, raw = "text", str(value)
                            if raw == "":
                                continue
                        cells.append(_cell_row(document, number, sheet.title,
                                               cell.row, cell.column, ctype, raw))
                        count += 1
                sheets.append(_sheet_row(document, number, sheet.title, visibility,
                                         sheet.max_row, sheet.max_column, count, True, ""))
            except Exception as error:
                sheets.append(_sheet_row(document, number, sheet.title, visibility,
                                         sheet.max_row, sheet.max_column, count, False,
                                         f"{type(error).__name__}: {error}"))
    finally:
        book.close()
    return _frame(cells, ANNEX_RAW_COLUMN_DTYPES), _frame(sheets, ANNEX_SHEET_COLUMN_DTYPES)


def find_tables(cells: pd.DataFrame) -> pd.DataFrame:
    """Locate the tables of one or more workbooks by their title.

    Returns, per table: document, sheet number and name, the range of cells
    with a value and the detected title. The title is the first text in the top
    left corner that is not the "Índice" link or the "PEMEX" banner. The sheet
    number is reported but is never what identifies a table.
    """
    rows: list[dict] = []
    texts = cells[cells["cell_type"] == "text"]
    for (document, number), sheet in cells.groupby(["document", "sheet_number"], sort=True):
        corner = texts[
            (texts["document"] == document) & (texts["sheet_number"] == number)
            & (texts["row"] <= _TITLE_ROWS) & (texts["column"] <= _TITLE_COLUMNS)
        ].sort_values(["row", "column"])
        title_row = None
        for candidate in corner.itertuples(index=False):
            # a cell with only spaces is no title (3T19 prints one above the real title)
            if candidate.raw_value.strip() and normalize_text(candidate.raw_value) not in _SKIP_TITLES:
                title_row = candidate
                break
        first, last = sheet["row"].min(), sheet["row"].max()
        left, right = sheet["column"].min(), sheet["column"].max()
        title = _FOOTNOTE.sub("", re.sub(r"\s+", " ", title_row.raw_value).strip()) if title_row else ""
        rows.append({
            "document": document, "sheet_number": number, "sheet_name": sheet["sheet_name"].iloc[0],
            "range": f"{cell_name(first, left)}:{cell_name(last, right)}",
            "title": title, "title_cell": title_row.cell if title_row else "",
            # Anexos 4T21D has no "Contenido" title: its index sheet (named Índice) lists the tables, and the first
            # listed title would be read as a table of its own.
            "kind": "index" if normalize_text(title) == "contenido"
            or normalize_text(sheet["sheet_name"].iloc[0]) == "indice" else "table",
        })
    return _frame(rows, ANNEX_TABLE_COLUMN_DTYPES)


def extract_annexes(paths) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Raw layer of several workbooks: ``(cells, sheets, tables)``."""
    all_cells, all_sheets = [], []
    for path in paths:
        cells, sheets = read_workbook(path)
        all_cells.append(cells)
        all_sheets.append(sheets)
    cells = pd.concat(all_cells, ignore_index=True) if all_cells else _frame([], ANNEX_RAW_COLUMN_DTYPES)
    sheets = pd.concat(all_sheets, ignore_index=True) if all_sheets else _frame([], ANNEX_SHEET_COLUMN_DTYPES)
    cells = cells.astype(ANNEX_RAW_COLUMN_DTYPES)
    sheets = sheets.astype(ANNEX_SHEET_COLUMN_DTYPES)
    return cells, sheets, find_tables(cells)
