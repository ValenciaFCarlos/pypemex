# pypemex

Open-source Python library that extracts the public financial, operating and fiscal data of Pemex into one unified, traceable format.

> **Status: alpha (0.0.1).** Phase 1 only: package skeleton, unified format and tests. No data extraction yet. The interface will change.

## Disclaimer

pypemex is **not official and not affiliated with Petróleos Mexicanos**. It gives no investment advice and does not redistribute data: each user downloads it from the official source.

## Attribution

Data from Pemex: **Información proporcionada por PEMEX / Information provided by PEMEX**. Every row in the unified format carries this attribution in its `attribution` column.

## Principle: extracts, does not decide how to calculate

pypemex **extracts** what the sources publish, with the original label. It does not decide how to calculate metrics.

- One package. Optional calculations live in `pypemex.calculations`, which the core never imports.
- Formulas are plain Python functions that the user can see and replace. `eval`, `exec` and `pandas.eval` are forbidden.
- Derived results use the `calc_` prefix and `derived=True`, and record the formula, its version, the inputs and the pypemex version. A derived result is never written into a core table.

## Intended usage (illustrative; defined in a later phase)

```python
import pypemex as pm

# pm.calculate(...), pm.formula(name), pm.calculate_with(function, ...)
```

## Unified format (long)

One row per datum, with these columns:

`date`, `period`, `period_type` (`quarter` or `cumulative`), `concept`, `original_label`, `unit`, `currency`, `value`, `source`, `document`, `page_or_table`, `version`, `derived`, `attribution`.

## Install (development)

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
```

## License

MIT. See `LICENSE`.
