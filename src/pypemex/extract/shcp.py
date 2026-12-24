"""Read the SHCP open-data CSV "Ingreso, gasto, financiamiento y resultados" (monthly, 2011 to the last published month).

Layout (verified on the real file, docs/shcp_discovery.md): 16 columns, one row per series, month and sector;
``CLAVE_DE_CONCEPTO`` identifies the series, ``SECTOR`` who it belongs to, ``MONTO`` the figure in the
unit of ``UNIDAD_DE_MEDIDA`` ("Miles de Pesos") on the base ``BASE_DE_REGISTRO`` ("Pagado"). The file is read
line by line from a 1 MB buffer; only the rows of the requested series are kept. Nothing is summed or
converted: a header that differs, a row that does not fit, an unknown month or a repeated
(series, sector, year, month) raises ``ShcpFormatError``.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

HEADER = (
    "CICLO", "MES", "CLAVE_DE_CONCEPTO", "NOMBRE", "TEMA", "SUBTEMA", "SECTOR", "AMBITO", "TIPO_DE_INFORMACION",
    "BASE_DE_REGISTRO", "UNIDAD_DE_MEDIDA", "PERIODO_INICIO", "PERIODO_FINAL", "FRECUENCIA", "DIFUSION", "MONTO",
)
MONTHS = {name: number for number, name in enumerate(
    "Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre".split(), start=1)}
_BUFFER_BYTES = 1024 * 1024


class ShcpFormatError(ValueError):
    """The SHCP file does not follow the recognised layout."""


@dataclass(frozen=True)
class ShcpCell:
    """One figure of one series in one month, as printed."""

    key: str          # CLAVE_DE_CONCEPTO, e.g. "XAB21"
    label: str        # NOMBRE, as printed
    sector: str       # SECTOR, as printed (trailing blanks removed)
    base: str         # BASE_DE_REGISTRO, e.g. "Pagado"
    unit: str         # UNIDAD_DE_MEDIDA, e.g. "Miles de Pesos"
    year: int
    month: int
    value: float
    period_end: str   # PERIODO_FINAL of the file ("2026-10"): the last month it holds
    line: int         # line of the CSV where the row sits
    document: str


def extract_shcp(path: str | Path, keys: list[str] | tuple[str, ...], first_year: int | None = None,
                 last_year: int | None = None, document: str | None = None) -> list[ShcpCell]:
    """The rows of the series ``keys`` between ``first_year`` and ``last_year`` (both included), in file order."""
    wanted = set(keys)
    if not wanted:
        raise ValueError("keys must name at least one series")
    path = Path(path)
    document = document or path.name
    cells: list[ShcpCell] = []
    seen_keys: set[str] = set()
    repeated: set[tuple] = set()
    with open(path, encoding="utf-8-sig", newline="", buffering=_BUFFER_BYTES) as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if tuple(header or ()) != HEADER:
            raise ShcpFormatError(f"{document}: the header differs from the one recognised: {header}")
        for row in reader:
            if len(row) != len(HEADER):
                raise ShcpFormatError(f"{document} line {reader.line_num}: {len(row)} columns, expected {len(HEADER)}")
            key = row[2]
            if key not in wanted:
                continue
            seen_keys.add(key)
            year = int(row[0])
            if (first_year is not None and year < first_year) or (last_year is not None and year > last_year):
                continue
            month = MONTHS.get(row[1])
            if month is None:
                raise ShcpFormatError(f"{document} line {reader.line_num}: unknown month {row[1]!r}")
            try:
                value = float(row[15])
            except ValueError as error:
                raise ShcpFormatError(f"{document} line {reader.line_num}: MONTO {row[15]!r} is not a number") from error
            sector = row[6].strip()
            identity = (key, sector, year, month)
            if identity in repeated:
                raise ShcpFormatError(f"{document} line {reader.line_num}: {identity} appears twice")
            repeated.add(identity)
            cells.append(ShcpCell(key=key, label=row[3].strip(), sector=sector, base=row[9], unit=row[10], year=year,
                                  month=month, value=value, period_end=row[12], line=reader.line_num, document=document))
    missing = sorted(wanted - seen_keys)
    if missing:
        raise ShcpFormatError(f"{document}: series not in the file: {missing}")
    return cells


def data_through(path: str | Path) -> str:
    """The last month the file holds (its ``PERIODO_FINAL``, e.g. "2026-10"), read from the first data row."""
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if tuple(header or ()) != HEADER:
            raise ShcpFormatError(f"{Path(path).name}: the header differs from the one recognised")
        first = next(reader, None)
    if not first or len(first) != len(HEADER):
        raise ShcpFormatError(f"{Path(path).name}: no data rows")
    return first[12]


def count_figures(path: str | Path, keys: list[str] | tuple[str, ...]) -> tuple[int, int]:
    """(rows with a figure in the whole file, rows with a figure of the series ``keys``): the cells of the raw layer."""
    wanted = set(keys)
    total = mapped = 0
    with open(path, encoding="utf-8-sig", newline="", buffering=_BUFFER_BYTES) as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if tuple(header or ()) != HEADER:
            raise ShcpFormatError(f"{Path(path).name}: the header differs from the one recognised: {header}")
        for row in reader:
            if len(row) != len(HEADER):
                raise ShcpFormatError(f"{Path(path).name} line {reader.line_num}: {len(row)} columns, expected {len(HEADER)}")
            try:
                float(row[15])
            except ValueError:
                continue
            total += 1
            mapped += row[2] in wanted
    return total, mapped


PEMEX_KEY_PREFIX = "XKC"   # key of the series whose SECTOR is "Petróleos Mexicanos (PEMEX)" (checked on the whole file)


def count_figures_pemex(path: str | Path, keys: list[str] | tuple[str, ...]) -> tuple[int, int]:
    """(rows with a figure of Pemex, rows with a figure of the series ``keys`` that are Pemex): the Pemex-only denominator (F29).

    Pemex is the series whose key starts with ``XKC``; the other sectors of the file (the public sector as a whole, the
    federal government, the other entities) are not counted.
    """
    wanted = set(keys)
    total = mapped = 0
    with open(path, encoding="utf-8-sig", newline="", buffering=_BUFFER_BYTES) as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if tuple(header or ()) != HEADER:
            raise ShcpFormatError(f"{Path(path).name}: the header differs from the one recognised: {header}")
        for row in reader:
            if len(row) != len(HEADER):
                raise ShcpFormatError(f"{Path(path).name} line {reader.line_num}: {len(row)} columns, expected {len(HEADER)}")
            if not row[2].startswith(PEMEX_KEY_PREFIX):
                continue
            try:
                float(row[15])
            except ValueError:
                continue
            total += 1
            mapped += row[2] in wanted
    return total, mapped


def figure_rows_by_series(path: str | Path) -> dict[str, tuple[str, int]]:
    """``{key: (SUBTEMA, rows with a figure)}`` over the whole file: the cells of the raw layer, by series (F28)."""
    out: dict[str, list] = {}
    with open(path, encoding="utf-8-sig", newline="", buffering=_BUFFER_BYTES) as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
        if tuple(header or ()) != HEADER:
            raise ShcpFormatError(f"{Path(path).name}: the header differs from the one recognised: {header}")
        for row in reader:
            if len(row) != len(HEADER):
                raise ShcpFormatError(f"{Path(path).name} line {reader.line_num}: {len(row)} columns, expected {len(HEADER)}")
            try:
                float(row[15])
            except ValueError:
                continue
            entry = out.setdefault(row[2], [row[5], 0])
            entry[1] += 1
    return {key: (subtema, count) for key, (subtema, count) in out.items()}
