"""Copy real annex sheets (from the repo cache) into tests/fixtures/annexes_sample.json.

Used once per mission to add the sheets a test needs: the sheet is copied cell by cell (text as text, numbers
with full precision), nothing is typed by hand. Usage:

    python tools/annex_fixture_sheets.py "Anexos 4T25D.xls" 4 5 6 --name-prefix F22-
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from pypemex.extract.pemex_annexes import read_workbook

FIXTURE = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "annexes_sample.json"
CACHE = Path(__file__).resolve().parents[1] / ".cache" / "pemex_annexes"


def sheet_rows(cells, number: int) -> list[list]:
    own = cells[cells["sheet_number"] == number]
    height, width = int(own["row"].max()), int(own["column"].max())
    rows = [[None] * width for _ in range(height)]
    for c in own[own["cell_type"].isin(["text", "number"])].itertuples(index=False):  # error cells (#DIV/0!) are left out
        rows[int(c.row) - 1][int(c.column) - 1] = float(c.raw_value) if c.cell_type == "number" else str(c.raw_value)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("book")
    parser.add_argument("sheets", nargs="+", type=int)
    parser.add_argument("--name-prefix", default="F22-")
    args = parser.parse_args()
    cells, _ = read_workbook(CACHE / args.book)
    sample = json.loads(FIXTURE.read_text(encoding="utf-8"))
    book = sample.setdefault(args.book, [])
    have = {name for name, _ in book}
    for number in args.sheets:
        name = f"{args.name_prefix}{number}"
        if name not in have:
            book.append([name, sheet_rows(cells, number)])
    with FIXTURE.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(sample, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
