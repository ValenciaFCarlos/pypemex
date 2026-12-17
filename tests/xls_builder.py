"""Writes a minimal BIFF8 ``.xls`` byte stream with the standard library only.

There is no way to trim a real ``.xls`` without a writer library (xlwt, not
approved), so the test workbooks are GENERATED here from small JSON specs whose
numbers and labels were copied from the real annexes. xlrd reads the raw BIFF
stream as it reads a real file. Limitation: a generated file has none of the
real file's formatting, merged cells or compound-document container.
"""
from __future__ import annotations

import struct

_BOF, _EOF, _CODEPAGE = 0x0809, 0x000A, 0x0042
_BOUNDSHEET, _DIMENSIONS, _NUMBER, _LABEL = 0x0085, 0x0200, 0x0203, 0x0204


def _record(kind: int, payload: bytes) -> bytes:
    return struct.pack("<HH", kind, len(payload)) + payload


def _bof(sheet: bool) -> bytes:
    return _record(_BOF, struct.pack("<HHHHII", 0x0600, 0x0010 if sheet else 0x0005, 0x0DBB, 0x07CC, 0, 6))


def _label(row: int, col: int, text: str) -> bytes:
    encoded = text.encode("utf-16-le")
    payload = struct.pack("<HHHHB", row, col, 0, len(text), 1) + encoded
    return _record(_LABEL, payload)


def _sheet_stream(rows: list[list]) -> bytes:
    ncols = max((len(r) for r in rows), default=0)
    out = [_bof(True), _record(_DIMENSIONS, struct.pack("<IIHHH", 0, len(rows), 0, ncols, 0))]
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if value is None or value == "":
                continue
            if isinstance(value, str):
                out.append(_label(r, c, value))
            else:
                out.append(_record(_NUMBER, struct.pack("<HHHd", r, c, 0, float(value))))
    out.append(_record(_EOF, b""))
    return b"".join(out)


def build_xls(sheets: list[tuple[str, list[list]]]) -> bytes:
    """``sheets``: ``[(sheet_name, rows)]``; a row is a list of str, number or None."""
    def boundsheet(name: str, offset: int) -> bytes:
        return _record(_BOUNDSHEET, struct.pack("<IBBBB", offset, 0, 0, len(name), 0) + name.encode("latin-1"))

    def globals_(offsets: list[int]) -> bytes:
        parts = [_bof(False), _record(_CODEPAGE, struct.pack("<H", 1200))]
        parts += [boundsheet(name, off) for (name, _), off in zip(sheets, offsets)]
        parts.append(_record(_EOF, b""))
        return b"".join(parts)

    streams = [_sheet_stream(rows) for _, rows in sheets]
    head = len(globals_([0] * len(sheets)))
    offsets, position = [], head
    for stream in streams:
        offsets.append(position)
        position += len(stream)
    return globals_(offsets) + b"".join(streams)
