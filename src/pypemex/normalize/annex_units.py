"""F30: the unit an annex sheet prints for a figure, read from the sheet itself.

The annex mappers give a figure the unit of the column header (``(MXN millones)``) or the one the curated concept carries; the
older workbooks print ``(Ps. MM)`` and ``(U.S.$MM)``, some rows print their unit in the label (``(MM$)``, ``(MMm3)``) and the
mapper left those cells with the unit ``unknown``. ``printed_annex_unit`` reads, for one figure, what the sheet prints and
where, from the most local place to the least: the header over the figure's column, the label of its row, a heading row above
it. The title block of the sheet is NOT used to decide anything (a unit printed once on a sheet need not be the unit of
every row). ``fill_unknown_units`` gives a cell whose unit is ``unknown`` the unit printed in one of those three places.
"""
from __future__ import annotations

import re

import pandas as pd

_TOKEN = re.compile(
    r"^(?:mbd|mbpced|mmbpced|mmbpce|mmpcd|mmcfd|mpcd|mt|mmt|km2?|mmb|mmbarriles|mmbtu|mmmbtu|pj|mmm3|mm\$|mmus\$|%|percent|"
    r"(?:mxn|usd|us\$|u\.s\.\$|ps\.?)\s*/\s*\w+|(?:mxn|usd) millones|ps\. ?mm|u\.s\.\$ ?mm|us\$ ?mm)$")
_PAREN = re.compile(r"\(([^()]+)\)")
_ALIAS = {"mxnmm": "millions|mxn", "usdmm": "millions|usd", "mm$": "millions|mxn", "mmus$": "millions|usd", "mxnmillones": "millions|mxn",
          "usdmillones": "millions|usd", "%": "percent", "mmbarriles": "mmb", "mmcfd": "mmpcd"}
_NAMES = {"mbd": "Mbd", "mbpced": "Mbpced", "mmbpced": "MMbpced", "mmbpce": "MMbpce", "mmpcd": "MMpcd", "mpcd": "Mpcd", "mt": "Mt",
          "mmt": "MMt", "mmb": "MMb", "mmbtu": "MMBtu", "mmmbtu": "MMMBtu", "pj": "PJ", "mmm3": "MMm3", "km": "km", "km2": "km2"}


def unit_key(text: str) -> str:
    """The unit a header or a label prints, as one lower-case key ('' when it prints none): ``millions|mxn`` for ``(MXN millones)``,
    ``(Ps. MM)`` and ``(MM$)``; ``millions|usd`` for ``(USD millones)`` and ``(U.S.$MM)``; ``percent``; the abbreviation otherwise."""
    flat = re.sub(r"\s+", " ", str(text)).strip()
    for group in [*reversed(_PAREN.findall(flat)), flat]:
        token = group.strip().lower()
        if not _TOKEN.match(token):
            continue
        token = token.replace("u.s.$", "usd").replace("us$", "usd").replace("ps.", "mxn").replace(" ", "")
        return _ALIAS.get(token, token.replace("/bpce", "/boe"))
    return ""


def assigned_key(unit: str, currency) -> str:
    """The key of the unit (and currency) a mapped annex row carries."""
    cur = "" if pd.isna(currency) or not currency else str(currency).lower()
    if unit == "millions":
        return f"millions|{cur}"
    if unit in ("percent", "%"):
        return "percent"
    return unit_key(f"({unit})") or str(unit).lower()


def printed_annex_levels(grid: dict, row: int, column: int, label: str) -> list[tuple[str, str]]:
    """``[(where, key), ...]`` for the figure at (``row``, ``column``) of a sheet, the most local first: the header over its column
    (read at or left of it), the label of its row, the nearest heading row above it (a row that prints no figure), the nearest row above that prints a unit in its label (``carried``: weak,
    it never contradicts a cell, see ``validate.unit_audit``). ``grid`` maps
    (row, column) to the text of the cell ('' for a figure)."""
    levels = []
    done = False
    for r in range(row - 1, 0, -1):
        for c in range(column, 2, -1):
            if grid.get((r, c)) and unit_key(grid[(r, c)]):
                levels.append(("column", unit_key(grid[(r, c)])))
                done = True
                break
        if done:
            break
    if unit_key(label):
        levels.append(("row", unit_key(label)))
    for r in range(row - 1, 0, -1):
        if any((r, c) in grid for c in range(3, column + 1)):
            continue
        found = next((unit_key(grid[(r, c)]) for c in (2, 1) if grid.get((r, c)) and unit_key(grid[(r, c)])), "")
        if found:
            levels.append(("heading", found))
            break
    for r in range(row - 1, 0, -1):          # a row above that prints a unit in its label: the rows under it are read in that unit
        found = next((unit_key(grid[(r, c)]) for c in (2, 1) if grid.get((r, c)) and unit_key(grid[(r, c)])), "")
        if found:
            levels.append(("carried", found))
            break
    return levels


def printed_annex_unit(grid: dict, row: int, column: int, label: str) -> tuple[str, str]:
    """``(key, where)`` of the most local place that prints a unit for the figure, or ``("", "")``."""
    levels = printed_annex_levels(grid, row, column, label)
    return (levels[0][1], levels[0][0]) if levels else ("", "")


def mapped_unit(key: str) -> tuple[str, str | None]:
    """``(unit, currency)`` in the vocabulary of the annex mappers for a printed key."""
    if key.startswith("millions|"):
        return "millions", key.split("|")[1].upper()
    if key == "percent":
        return "percent", None
    if "/" in key:
        cur, per = key.split("/", 1)
        return f"{cur.upper()}/{per if per in ('b', 'kilo', 't') else per.replace('mmbtu', 'MMBtu')}", cur.upper()
    return _NAMES.get(key, key), None


_CELL = re.compile(r"^sheet \d+: .* \| ([A-Z]+)(\d+)(?: \| .*)?$")


def text_grid(grid: dict) -> dict:
    """The grid the annex mappers use (``(type, value)`` per cell) as the text grid of this module."""
    return {rc: (v[1] if v[0] == "text" else "") for rc, v in grid.items()}


def fill_unknown_units(rows: list[dict], grid: dict) -> int:
    """Give the rows of one sheet whose unit is ``unknown`` (or ``ratio``, when its own label prints one) the unit the sheet prints for
    the figure (header over its column, label of its row, heading above it; a unit only carried down from a row above is not used). ``grid`` is the text grid. Returns how many were given one."""
    done = 0
    for row in rows:
        if row["unit"] not in ("unknown", "ratio"):
            continue
        found = _CELL.match(row["page_or_table"])
        if not found:
            continue
        column = 0
        for letter in found.group(1):
            column = column * 26 + ord(letter) - 64
        levels = printed_annex_levels(grid, int(found.group(2)), column, row["original_label"])
        if row["unit"] == "ratio":      # two rows divided: only the label of the row can name its unit
            levels = [lv for lv in levels if lv[0] == "row"]
        key = next((k for w, k in levels if w != "carried"), "")
        if key:
            row["unit"], currency = mapped_unit(key)
            if currency:
                row["currency"] = currency
            done += 1
    return done
