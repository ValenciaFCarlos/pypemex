"""Simple tables and note sentences of the audited statements (PDF), read from the one-pass text.

Every item is located by CONTENT (a heading, a row label, a sentence) and never by
page number. Each one is read only if the page gives certainty: exactly one page
holds it, the column years are printed and as many as the amounts, every amount has
the printed shape, and the unit line is on the page. Otherwise ``StatementFormatError``:
that item is SIN EVIDENCIA for that PDF and nothing is guessed. Amounts are as
printed, in thousands of pesos, with the sign printed (parentheses are negative).

Items (``concept`` is ``<table>|<kind>``):

* ``cash_flow|duties_and_taxes_paid`` / ``cash_flow|profit_duties_and_welfare_duty_paid``
  and ``cash_flow|interest_paid``: rows of the cash flow statement (three years).
  The duties row changed its label (and scope) in 2025; the two concepts are not merged.
* ``debt_movement|interest_accrued`` / ``debt_movement|interest_paid``: rows "Intereses devengados" and
  "Intereses (pagados)" of the debt movement note (two years). Its paid row differs from the cash flow
  statement's in 2022 and 2023 (both are printed; neither is corrected).
* ``exchange_result|net`` and ``exchange_result|debt``: the sentence of the risk note
  "PEMEX registró ... en cambios, neta, por ... que incluye ... la variación cambiaria de la deuda por ...".
* ``extraction_duty_note|accrued``, ``|credit_applied``, ``|net_of_credit`` (DEXTH) and
  ``exploration_duty_note|accrued`` (DEXPH): sentences of the duties note. In 2018-2020 the
  PDF says "pagos netos" / "pagos" (paid), not "causó" (accrued): kinds ``paid_net`` and ``paid``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pypemex.extract.pdf_text import read_pages
from pypemex.extract.pemex_statements import StatementFormatError

MIN_YEAR = 2018  # earlier PDFs change format and are not read

_UNIT = re.compile(r"Cifras expresadas en miles de pesos", re.I)
_AMOUNT = r"\(\s*\d{1,3}(?:,\d{3})+\s*\)|\d{1,3}(?:,\d{3})+"
_YEARS_SENTENCE = re.compile(r"31 de diciembre de ((?:20\d\d\s*,\s*)*20\d\d(?:\s+y\s+20\d\d)?)", re.I)


@dataclass(frozen=True)
class StatementCell:
    """One printed figure of one year."""

    concept: str         # "<table>|<kind>"
    year: int            # the year of the column or of the sentence
    value: int           # thousands of pesos, sign as printed
    original_label: str  # row label or sentence wording, as printed (whitespace collapsed)
    page: int            # 1-based
    document: str
    unit: str = "thousands"
    currency: str = "MXN"
    period_type: str = "annual"


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _number(token: str) -> int:
    token = token.strip()
    negative = token.startswith("(")
    value = int(re.sub(r"[^\d]", "", token))
    return -value if negative else value


def _pages(pdf_or_pages) -> list[str]:
    if isinstance(pdf_or_pages, (str, Path)):
        return read_pages(pdf_or_pages)
    return list(pdf_or_pages)


def _years(text: str) -> list[int]:
    """The years of 'por los años terminados el 31 de diciembre de 2025, 2024 y 2023'."""
    match = _YEARS_SENTENCE.search(_flat(text))
    if match is None:
        raise StatementFormatError("the closing years of the table were not printed")
    return [int(y) for y in re.findall(r"20\d\d", match.group(1))]


def _check_years(years: list[int], count: int) -> None:
    if len(years) != count or any(a - b != 1 for a, b in zip(years, years[1:])):
        raise StatementFormatError(f"expected {count} consecutive years in descending order, found {years}")


def _the_one(found: list, what: str):
    if len(found) != 1:
        raise StatementFormatError(f"expected {what} on one page, found {len(found)}")
    return found[0]


def _row_values(line: str, label_end: int, count: int) -> list[int]:
    rest = line[label_end:].strip()
    tokens = re.findall(_AMOUNT, rest)
    if len(tokens) != count or _flat(re.sub(_AMOUNT, "", rest)) != "":
        raise StatementFormatError(f"the row {line!r} does not hold exactly {count} printed amounts")
    return [_number(t) for t in tokens]


def _row_cells(text: str, pattern: re.Pattern, concept: str, years: list[int], page: int, document: str):
    """One list of cells per line of the page that starts with the row label."""
    rows = []
    for line in text.split("\n"):
        line = line.strip()
        match = pattern.match(line)
        if match:
            values = _row_values(line, match.end(), len(years))
            rows.append([StatementCell(concept, y, v, _flat(match.group(1)), page, document)
                         for y, v in zip(years, values, strict=True)])
    return rows


# ---- cash flow statement ------------------------------------------------------------------------

_CASH_FLOW_HEADING = re.compile(r"Estados consolidados del flujos? de efectivo", re.I)
_DUTIES_ROWS = (
    (re.compile(r"^(Impuestos pagados|Impuestos y derechos a la utilidad pagados|Derechos e impuestos a la utilidad pagados)(?=\s+[\(\d])"),
     "cash_flow|duties_and_taxes_paid"),
    (re.compile(r"^(Derechos a la utilidad y Derecho Petrolero del bienestar pagados)(?=\s+[\(\d])"),
     "cash_flow|profit_duties_and_welfare_duty_paid"),
)
_INTEREST_ROW = re.compile(r"^(Intereses pagados)(?=\s+[\(\d])")


def extract_cash_flow_lines(pdf_or_pages, document: str = "") -> list[StatementCell]:
    """Duties paid and interest paid, three years each, from the cash flow statement."""
    found = [(i + 1, t) for i, t in enumerate(_pages(pdf_or_pages))
             if _CASH_FLOW_HEADING.search("\n".join(t.split("\n")[:10]))]
    page, text = _the_one(found, "the cash flow statement")
    if not _UNIT.search(_flat(text)):
        raise StatementFormatError("the unit ('Cifras expresadas en miles de pesos') is not on the cash flow page")
    years = _years(text)
    _check_years(years, 3)
    duties = [row for pattern, concept in _DUTIES_ROWS
              for row in _row_cells(text, pattern, concept, years, page, document)]
    interest = _row_cells(text, _INTEREST_ROW, "cash_flow|interest_paid", years, page, document)
    return (_the_one([(r,) for r in duties], "one duties-paid row in the cash flow statement")[0]
            + _the_one([(r,) for r in interest], "one interest-paid row in the cash flow statement")[0])


# ---- debt movement note -----------------------------------------------------------------------------

_DEBT_HEADING = re.compile(r"^Movimientos de la deuda:", re.M)
_DEBT_INTEREST = re.compile(r"^(Intereses \(pagados\)|Intereses pagados)(?=\s+[\(\d])")
_DEBT_ACCRUED = re.compile(r"^(Intereses devengados)(?:\s*\(\s*(?:[ivx]+|\d)\s*\))*(?=\s+[\(\d])")


def extract_debt_interest(pdf_or_pages, document: str = "") -> list[StatementCell]:
    """The interest rows of the debt movement note, two years: accrued ('Intereses devengados') and paid."""
    found = [(i + 1, t) for i, t in enumerate(_pages(pdf_or_pages)) if _DEBT_HEADING.search(t)]
    page, text = _the_one(found, "the debt movement table")
    if not _UNIT.search(_flat(text)):
        raise StatementFormatError("the unit is not on the debt movement page")
    lines = text.split("\n")
    at = next(i for i, line in enumerate(lines) if _DEBT_HEADING.match(line))
    header = lines[at - 1] if at else ""
    years = [int(y) for y in re.findall(r"20\d\d", re.sub(r"\([^)]*\)", "", header))]
    _check_years(years, 2)
    body = "\n".join(lines[at:])
    accrued = _row_cells(body, _DEBT_ACCRUED, "debt_movement|interest_accrued", years, page, document)
    paid = _row_cells(body, _DEBT_INTEREST, "debt_movement|interest_paid", years, page, document)
    return (_the_one([(r,) for r in accrued], "one interest-accrued row in the debt movement table")[0]
            + _the_one([(r,) for r in paid], "one interest-paid row in the debt movement table")[0])


# ---- exchange result sentence --------------------------------------------------------------------------

_FX_SENTENCE = re.compile(
    r"PEMEX registr[óo],?\s+(?P<head>.*?)\s+por\s+(?P<net>\$.*?),?\s+respectivamente,?\s+que incluye principalmente la "
    r"variaci[óo]n cambiaria de la deuda por\s+(?P<debt>\$.*?),?\s+respectivamente"
)
_DOLLAR_AMOUNT = re.compile(r"\$\s*(" + _AMOUNT + r")")


def _dollar_amounts(segment: str, count: int) -> list[int]:
    amounts = _DOLLAR_AMOUNT.findall(segment)
    leftover = _flat(_DOLLAR_AMOUNT.sub("", segment)).replace(",", "").strip()
    if len(amounts) != count or leftover not in ("", "y", "y y"):
        raise StatementFormatError(f"expected {count} amounts in {segment!r}")
    return [_number(a) for a in amounts]


def extract_exchange_result(pdf_or_pages, document: str = "") -> list[StatementCell]:
    """Net exchange result and the part of it that is the exchange variation of the debt."""
    found = []
    for index, text in enumerate(_pages(pdf_or_pages)):
        flat = _flat(text)
        if "variación cambiaria de la deuda por" in flat:
            found.append((index + 1, flat))
    page, flat = _the_one(found, "the exchange result sentence")
    match = _FX_SENTENCE.search(flat)
    if match is None:
        raise StatementFormatError("the exchange result sentence is not in the recognised wording")
    if not _UNIT.search(flat):
        raise StatementFormatError("the unit is not on the exchange result page")
    head = match.group("head")
    years = [int(y) for y in re.findall(r"20\d\d", head)]
    _check_years(years, len(years))
    if len(years) < 2:
        raise StatementFormatError(f"expected several years in the exchange sentence, found {years}")
    label = re.search(r"\b(?:un|una)\s+((?:\(?(?:utilidad|rendimiento|p[ée]rdida)).*)$", head)
    net_label = (_flat(label.group(1)) if label else _flat(head)).rstrip(",")
    cells = []
    for concept, key, text in (("exchange_result|net", "net", net_label),
                               ("exchange_result|debt", "debt", "variación cambiaria de la deuda")):
        values = _dollar_amounts(match.group(key), len(years))
        cells += [StatementCell(concept, y, v, text, page, document) for y, v in zip(years, values, strict=True)]
    return cells


# ---- DEXTH and DEXPH sentences ------------------------------------------------------------------------

_DEXTH_HEADING = re.compile(r"Derecho de Extracci[óo]n de Hidrocarburos \(DEXTH\)", re.I)
_DEXPH_HEADING = re.compile(r"Derecho de Exploraci[óo]n de Hidrocarburos \(DEXPH\)", re.I)
_AFTER_DEXPH = re.compile(r"Impuesto por la actividad de Exploraci[óo]n y Extracci[óo]n de Hidrocarburos", re.I)
_SENTENCE = re.compile(
    r"^Durante (?P<years>20\d\d(?: y 20\d\d)?),? Pemex Exploraci[óo]n y Producci[óo]n "
    r"(?P<verb>caus[óo]|realiz[óo] pagos(?: netos)?) (?:de )?este derecho por un total de "
    r"(?P<totals>\$\s*[\d,]+(?: y \$\s*[\d,]+)?)(?P<rest>.*)$"
)
_CREDIT = re.compile(r"por un monto de \$\s*(\d{1,3}(?:,\d{3})+)")
_NET = re.compile(r"quedando \$\s*(\d{1,3}(?:,\d{3})+)")
_KIND = {"causó": "accrued", "realizó pagos netos": "paid_net", "realizó pagos": "paid"}


def _section(pages: list[str], heading: re.Pattern, stop: re.Pattern, what: str) -> tuple[int, str]:
    found = [i for i, text in enumerate(pages) if heading.search(_flat(text))]
    index = _the_one(found, f"the {what} heading")
    if not _UNIT.search(_flat(pages[index])):
        raise StatementFormatError(f"the unit is not on the {what} page")
    flat = _flat(pages[index] + "\n" + (pages[index + 1] if index + 1 < len(pages) else ""))
    start = heading.search(flat).end()
    end = stop.search(flat, start)
    return index + 1, flat[start:end.start() if end else len(flat)]


def _duty_cells(section: str, prefix: str, page: int, document: str) -> list[StatementCell]:
    cells: list[StatementCell] = []
    for chunk in re.split(r"(?=Durante )", section):
        match = _SENTENCE.match(chunk.strip())
        if match is None:
            continue
        years = [int(y) for y in re.findall(r"20\d\d", match.group("years"))]
        _check_years(years, len(years))
        totals = [_number(t) for t in re.findall(r"\d{1,3}(?:,\d{3})+", match.group("totals"))]
        if len(totals) != len(years):
            raise StatementFormatError(f"{len(years)} years but {len(totals)} amounts in {chunk[:80]!r}")
        verb = match.group("verb").lower()
        label = _flat(chunk.strip()[match.start("verb"):match.start("totals")])
        cells += [StatementCell(f"{prefix}|{_KIND[verb]}", y, v, label, page, document)
                  for y, v in zip(years, totals, strict=True)]
        rest = match.group("rest")
        for pattern, kind, wording in ((_CREDIT, "credit_applied", "se acreditó el Decreto de beneficio fiscal por un monto de"),
                                       (_NET, "net_of_credit", "quedando")):
            found = pattern.findall(rest)
            if found:
                if len(years) != 1 or len(found) != 1:
                    raise StatementFormatError(f"cannot assign the credit or net amount to one year in {chunk[:80]!r}")
                cells.append(StatementCell(f"{prefix}|{kind}", years[0], _number(found[0]), wording, page, document))
    keys = [(c.concept, c.year) for c in cells]
    if len(keys) != len(set(keys)):
        raise StatementFormatError("the same year is printed twice in the duty note")
    if not cells:
        raise StatementFormatError("no duty sentence in the recognised wording")
    return cells


def extract_extraction_duty(pdf_or_pages, document: str = "") -> list[StatementCell]:
    """DEXTH: the amount the sentence prints (accrued, or paid net before 2021), the decree credit and the net."""
    page, section = _section(_pages(pdf_or_pages), _DEXTH_HEADING, _DEXPH_HEADING, "DEXTH")
    return _duty_cells(section, "extraction_duty_note", page, document)


def extract_exploration_duty(pdf_or_pages, document: str = "") -> list[StatementCell]:
    """DEXPH: the amount the sentence prints (accrued, or paid before 2021)."""
    page, section = _section(_pages(pdf_or_pages), _DEXPH_HEADING, _AFTER_DEXPH, "DEXPH")
    return _duty_cells(section, "exploration_duty_note", page, document)


# ---- all tables in one pass -----------------------------------------------------------------------------

TABLES = {
    "cash_flow": extract_cash_flow_lines,
    "debt_interest": extract_debt_interest,
    "exchange_result": extract_exchange_result,
    "extraction_duty": extract_extraction_duty,
    "exploration_duty": extract_exploration_duty,
}


def extract_statement_tables(
    pdf_path: str | Path, tables: list[str] | None = None, document: str | None = None
) -> tuple[list[StatementCell], dict[str, str]]:
    """Every table from one PDF, reading the PDF text once. Returns (cells, {table: why it is SIN EVIDENCIA})."""
    path = Path(pdf_path)
    pages = read_pages(path)
    document = document or path.name
    cells: list[StatementCell] = []
    errors: dict[str, str] = {}
    for name in tables or list(TABLES):
        if name not in TABLES:
            raise ValueError(f"unknown table {name!r}; choose from {sorted(TABLES)}")
        try:
            cells += TABLES[name](pages, document)
        except StatementFormatError as error:
            errors[name] = str(error)
    return cells, errors
