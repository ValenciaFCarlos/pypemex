"""Debt by term from the audited financial statements (PDF): the maturity horizon table.

The table is the note "horizonte de vencimientos de la deuda": one row, labelled
"Vencimientos del total principal e intereses de la deuda (en moneda nacional)",
under six columns (five years and "<year> en adelante") plus a total, in thousands
of pesos. It is located by CONTENT (its row label), never by page number, because
the page changes every year. If the table cannot be read with certainty (label
missing, columns not parseable, the six buckets do not add to the printed total)
nothing is returned: the caller gets a ``StatementFormatError`` and the figure is
SIN EVIDENCIA. The library never forces a layout it does not recognise.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

ROW_LABEL = "Vencimientos del total principal e intereses de la deuda (en moneda nacional)"
_LABEL = re.compile(
    r"Vencimientos del total principal e intereses de la deuda \(en moneda nacional\)", re.I
)
_HEADER_TOKENS = re.compile(r"(?:(?:20\d{2}|en|adelante|Total)\s+)+$", re.I)
_NUMBERS = re.compile(r"\s*\$?\s*(\d{1,3}(?:,\d{3})+)")
_UNIT = re.compile(r"Cifras expresadas en miles de pesos", re.I)
_BUCKETS = 6  # five single years and the last "<year> en adelante"


class StatementFormatError(ValueError):
    """The debt maturity table is missing or its format is not the one recognised."""


@dataclass(frozen=True)
class DebtMaturityHorizon:
    """The table as published: six buckets and the total, in thousands of pesos."""

    document: str        # PDF file name
    page: int            # 1-based page where the row was found
    row_label: str       # the row label as printed (whitespace collapsed)
    headers: tuple[str, ...]  # "2026", ..., "2031 en adelante", "Total"
    values: tuple[int, ...]   # same order, thousands of pesos, as printed
    unit: str            # "thousands"
    currency: str        # "MXN"

    @property
    def fiscal_year(self) -> int:
        """The closing year: the year before the first bucket."""
        return int(self.headers[0]) - 1


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_horizon_text(text: str, document: str = "", page: int = 0) -> DebtMaturityHorizon:
    """Read the table from the text of one page; raise ``StatementFormatError`` if it is not certain."""
    flat = _flat(text)
    labels = list(_LABEL.finditer(flat))
    if len(labels) != 1:
        raise StatementFormatError(f"expected one row label of the maturity table, found {len(labels)}")
    label = labels[0]
    header = _HEADER_TOKENS.search(flat[: label.start()] + " ")
    if header is None:
        raise StatementFormatError("the column headers before the row label were not recognised")
    tokens = header.group(0).split()
    years = [t for t in tokens if t.isdigit()]
    if tokens[-1].lower() != "total" or len(years) != _BUCKETS or len(set(years)) != _BUCKETS:
        raise StatementFormatError(f"expected six year columns and a total, found {tokens}")
    # "2031 en adelante" may be split by the layout ("2031 en" above, "adelante" beside "Total")
    onward = [tokens[i - 1] for i, t in enumerate(tokens) if t.lower() == "en" and i > 0 and tokens[i - 1].isdigit()]
    if "adelante" not in [t.lower() for t in tokens]:
        raise StatementFormatError(f"the last column is not 'en adelante': {tokens}")
    numbers = sorted(int(y) for y in years)
    if len(onward) != 1 or int(onward[0]) != numbers[-1] or numbers[-1] - numbers[0] != _BUCKETS - 1:
        raise StatementFormatError(f"the year columns are not five consecutive years and an 'en adelante': {tokens}")
    headers = tuple(str(y) for y in numbers[:-1]) + (f"{numbers[-1]} en adelante", "Total")
    values: list[int] = []
    position = label.end()
    for _ in range(_BUCKETS + 1):
        found = _NUMBERS.match(flat, position)
        if found is None:
            raise StatementFormatError(f"expected {_BUCKETS + 1} amounts after the row label, found {len(values)}")
        values.append(int(found.group(1).replace(",", "")))
        position = found.end()
    if sum(values[:_BUCKETS]) != values[_BUCKETS]:
        raise StatementFormatError(
            f"the six buckets add to {sum(values[:_BUCKETS])}, the printed total is {values[_BUCKETS]}"
        )
    if not _UNIT.search(flat):
        raise StatementFormatError("the unit ('Cifras expresadas en miles de pesos') is not on the page")
    return DebtMaturityHorizon(
        document=document, page=page, row_label=label.group(0), headers=headers,
        values=tuple(values), unit="thousands", currency="MXN",
    )


def _scan_order(count: int) -> Iterator[int]:
    """Page indexes to try: from the middle of the document on, then the start.

    The note sits about half way through; the order only saves time, the table is
    still found by its content wherever it is.
    """
    start = int(count * 0.4)
    yield from range(start, count)
    yield from range(0, start)


def find_debt_maturity_horizon(pdf_path: str | Path) -> DebtMaturityHorizon:
    """Find the maturity-horizon table by its row label in the pages of an audited-statements PDF.

    Raises ``StatementFormatError`` if no page holds the row, if more than one
    page holds it, or if the one that does cannot be read with certainty.
    """
    import pdfplumber  # imported here: the rest of the library never needs it

    path = Path(pdf_path)
    found: list[tuple[int, str]] = []
    with pdfplumber.open(path) as pdf:
        for index in _scan_order(len(pdf.pages)):
            text = pdf.pages[index].extract_text() or ""
            if _LABEL.search(_flat(text)):
                found.append((index + 1, text))
    if len(found) > 1:
        raise StatementFormatError(
            f"{path.name}: the maturity row appears on more than one page {[p for p, _ in found]}"
        )
    if not found:
        raise StatementFormatError(f"{path.name}: no page holds the debt maturity row")
    page, text = found[0]
    return parse_horizon_text(text, document=path.name, page=page)
