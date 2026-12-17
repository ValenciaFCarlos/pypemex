# pypemex.calculations

Optional calculations. The rule:

- Calculations are optional. The core never imports this package.
- Formulas are visible and replaceable by the user (plain Python functions). No `eval`, `exec` or `pandas.eval`.
- Every result is marked `derived=True`, its concept starts with `calc_`, and it records its formula, the formula version, the inputs and the pypemex version.
- A derived result is never written into a core table.
