"""Optional calculations. The core never imports this package. See README.md.

    from pypemex import calculations as calc
    result = calc.calculate(frame)                       # every formula whose inputs the frame holds
    calc.formula("net_margin")                           # definition, version, source, function
    calc.calculate_with(my_function, frame, replaces="net_margin")   # the user's own formula
    calc.common_size(frame, "ebitda")                    # any line as a percent of revenue (auxiliary, not a formula)
"""
from pypemex.calculations import formulas as _formulas  # noqa: F401  (registers the formulas)
from pypemex.calculations.engine import (
    EXTRA_COLUMNS,
    RESULT_COLUMNS,
    Formula,
    Input,
    calculate,
    calculate_with,
    formula,
    list_formulas,
    validate_result,
)
from pypemex.calculations.common_size import common_size
from pypemex.calculations.formulas import KPI_TABLE_I37, KPI_TABLE_I45

__all__ = [
    "EXTRA_COLUMNS", "Formula", "Input", "KPI_TABLE_I37", "KPI_TABLE_I45", "RESULT_COLUMNS",
    "calculate", "calculate_with", "common_size", "formula", "list_formulas", "validate_result",
]
