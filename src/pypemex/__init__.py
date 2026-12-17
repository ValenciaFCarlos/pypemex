"""pypemex: extracts public Pemex data into one unified format.

Not official and not affiliated with Petróleos Mexicanos.
The core never imports pypemex.calculations (optional, user-replaceable).
"""
from pypemex.schema import (
    ATTRIBUTION_PEMEX,
    COLUMNS,
    RAW_COLUMNS,
    SchemaError,
    make_frame,
    make_raw_frame,
    validate_frame,
    validate_raw_frame,
)

__version__ = "0.0.1"

__all__ = [
    "ATTRIBUTION_PEMEX",
    "COLUMNS",
    "RAW_COLUMNS",
    "SchemaError",
    "__version__",
    "make_frame",
    "make_raw_frame",
    "validate_frame",
    "validate_raw_frame",
]
