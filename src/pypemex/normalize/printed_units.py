"""F29: the unit a row of a BDI table prints in its own label or in the heading above it, when the raw layer left it with the
unit line of the table.

The raw layer reads a unit from the label only when it matches its unit pattern, so ``Reservas de gas seco (MMMpc)`` (RSVREG)
and the rows under ``Valor (MM$)``, ``Valor (MMUS$)`` or ``Precios (US$/b)`` (MESTADOP, DAESOPS, AEPSPMX1) kept "millones de
barriles de petróleo crudo equivalente" or "miles de barriles diarios". The raw layer and the ``cell_id`` of every cell (the
unit enters the hash) are NOT changed; only the mapped (homologated) rows take the unit this module reads. The unit is the
printed token, as printed: nothing is converted, expanded or guessed.

Rules (applied only to a cell whose raw ``unit_source`` is ``table``):

1. The last parenthesis of the row label that is one of the printed units below is the unit of the row.
2. Otherwise, if the headings above the row print exactly one of those units, that is the unit of the row. Two different units
   (for example ``Valor (MMUS$) > Petroquímicos (Mt)``) are a conflict the table itself does not resolve: the raw unit stays.
"""
from __future__ import annotations

import re

_PAREN = re.compile(r"\(([^()]+)\)")
# Units whose printed token can only be a currency, a price or a gas volume that the unit line of the table cannot be:
# the table line is a volume of liquids (miles de barriles diarios) or of oil equivalent.
PRINTED_UNIT = re.compile(r"^(?:MMMpc|MM\$|MMUS\$|US\$/\w+)$")
# A unit a heading prints that is NOT one of the corrected ones: it makes a heading chain ambiguous.
_OTHER_UNIT = re.compile(r"^(?:Mt|Mb|Mbd|Mbpced|MMpcd|MMpc|MMb|Mmbpce)$", re.I)


def printed_unit(section: str, label: str, unit: str, unit_source: str) -> str:
    """The unit of one raw cell for the mapped layer (``unit`` when nothing above applies)."""
    if unit_source != "table":
        return unit
    for group in reversed(_PAREN.findall(label)):
        if PRINTED_UNIT.match(group.strip()):
            return group.strip()
    found: list[str] = []
    other = False
    for heading in section.split(" > "):
        for group in _PAREN.findall(heading):
            token = group.strip()
            if PRINTED_UNIT.match(token):
                found.append(token)
            elif _OTHER_UNIT.match(token):
                other = True
    if len(set(found)) == 1 and not other:
        return found[0]
    return unit
