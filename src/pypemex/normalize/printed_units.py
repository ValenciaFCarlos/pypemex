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
import unicodedata

from pypemex.normalize.proven_units import PROVEN_UNITS, UNIT_TO_CONFIRM

_PAREN = re.compile(r"\(([^()]+)\)")
# Units whose printed token can only be a currency, a price or a gas volume that the unit line of the table cannot be:
# the table line is a volume of liquids (miles de barriles diarios) or of oil equivalent.
PRINTED_UNIT = re.compile(r"^(?:MMMpc|MM\$|MMUS\$|US\$/\w+)$")
# A unit a heading prints that is NOT one of the corrected ones: it makes a heading chain ambiguous.
_OTHER_UNIT = re.compile(r"^(?:Mt|Mb|Mbd|Mbpced|MMpcd|MMpc|MMb|Mmbpce)$", re.I)


# F30: the same unit printed in two ways (the abbreviation of a row or a heading, the words of the table's unit line).
_UNIT_NAMES = {
    "Mt": ("mt", "miles de toneladas"), "MMt": ("mmt", "millones de toneladas"),
    "MMpcd": ("mmpcd", "millones de pies cubicos diarios"), "MMpc": ("mmpc", "millones de pies cubicos"),
    "MMMpc": ("mmmpc", "miles de millones de pies cubicos"), "Mbd": ("mbd", "miles de barriles diarios"),
    "Mbpced": ("mbpced", "miles de barriles de petroleo crudo equivalente diarios"),
    "Mmbpce": ("mmbpce", "millones de barriles de petroleo crudo equivalente"),
    "MMb": ("mmb", "millones de barriles"), "Mb": ("mb", "miles de barriles"), "MMm3": ("mmm3", "millones de metros cubicos"),
    "MM$": ("mm$", "millones de pesos", "ps. mm"), "MMUS$": ("mmus$", "millones de dolares", "u.s.$mm", "us$mm"),
    "US$/b": ("us$/b",), "US$/MMBtu": ("us$/mmbtu",),
}
_UNIT_KEY = {name: key for key, names in _UNIT_NAMES.items() for name in names}
# A parenthesis that prints one of the units above (abbreviation as the BDI prints it).
UNIT_TOKEN = re.compile("^(?:" + "|".join(re.escape(n) for n in sorted((n for ns in _UNIT_NAMES.values() for n in ns if len(n) < 12),
                                                                       key=len, reverse=True)) + r"|US\$/\w+)$", re.I)


def unit_key(text: str) -> str:
    """The unit as one key (``Mt`` for ``Mt`` and ``miles de toneladas``); the text itself, folded, when it is not a known one."""
    folded = "".join(c for c in unicodedata.normalize("NFD", str(text).lower()) if unicodedata.category(c) != "Mn")
    folded = re.sub(r"\s+", " ", folded.replace("�", "").strip())
    return _UNIT_KEY.get(folded) or _UNIT_KEY.get(re.sub(r"\s*\(.*?\)\s*", "", folded)) or folded


def unit_tokens(text: str) -> list[str]:
    """The parentheses of a label or heading that print a known unit, in order, as printed."""
    return [g.strip() for g in _PAREN.findall(text) if UNIT_TOKEN.match(g.strip())]


def printed_unit(section: str, label: str, unit: str, unit_source: str, table: str = "") -> str:
    """The unit of one raw cell for the mapped layer (``unit`` when nothing above applies).

    F30: before the heading rule, a (table, heading path, row label) whose unit was proved in ``proven_units`` takes the
    proved unit: the children of a heading that prints a unit add up to it, or the same series is printed with its unit
    in another table (``validate.unit_proofs`` derives the proofs; a test repeats them over the cache)."""
    if unit_source != "table":
        return unit
    for group in reversed(_PAREN.findall(label)):
        if PRINTED_UNIT.match(group.strip()):
            return group.strip()
    proved = PROVEN_UNITS.get((table, section, label)) or PROVEN_UNITS.get((table, section, None))
    if proved:
        return unit if unit_key(proved) == unit_key(unit) else proved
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


UNIT_TO_CONFIRM_NOTE = "unit to be confirmed: a heading prints another unit than the table line and nothing proves which one the row has"


def unit_to_confirm(section: str, label: str, unit_source: str, table: str = "") -> bool:
    """True for a row that keeps the unit line of its table although a heading above it prints another unit (F30)."""
    return unit_source == "table" and (table, section, label) in UNIT_TO_CONFIRM
