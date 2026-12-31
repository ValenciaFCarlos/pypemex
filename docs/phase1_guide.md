# Phase 1 guide: what each file does

Plain-language map of the skeleton. Goal: you can explain and maintain every piece.

## Top level

- `pyproject.toml`: the package's ID card. Name, version, license, dependencies (`pandas`), the `pypemex` command, and where the code lives (`src/`). `pip install -e .` reads this file.
- `README.md`: the front page. What the library is, the "not official" notice, the attribution, the rule "extracts, does not decide how to calculate".
- `LICENSE`: MIT. Anyone may use the code; nobody can sue the author for how it works.
- `.gitignore`: files git must never save: the virtual environment, caches, downloaded data, secrets, and local working folders (they may contain personal data).
- `.venv/`: the private Python installation for this project (pytest and pandas). Not saved in git.

## `src/pypemex/` (the library)

- `__init__.py`: what you get with `import pypemex as pm`: the version, the attribution text and the schema helpers. It does NOT import `calculations`.
- `schema.py`: the heart of phase 1.
  - `COLUMNS`: the 15 columns of the unified long format, each with a type.
  - `make_frame(rows)`: builds a table with exactly those columns and types.
  - `validate_frame(frame)`: raises `SchemaError` if a table breaks the format (missing column, wrong type, `period_type` not one of `PERIOD_TYPES` (`month`, `quarter`, `cumulative`, `annual`, `instant`, `day`), a derived row without the `calc_` prefix).
  - `RAW_COLUMNS` and `make_raw_frame`: the raw layer, one row per cell as it appears in the document, with no interpretation.
  - `ATTRIBUTION_PEMEX`: the required attribution text.
- `sources/manifest.py`: the source register. `ManifestEntry` has `url`, `download_date`, `sha256`, `version`. `sha256_file(path)` computes the file's fingerprint: if one byte changes, the fingerprint changes. That is how we prove which exact document we used.
- `catalog/concepts.py`: the list of concepts (15 so far, from the SEC EDGAR labels). Each has an English canonical name, the label exactly as the source publishes it, and the source. Three cash-flow labels are marked UNVERIFIED because the inventory did not give the exact tag. `load_catalog()` returns it as a table.
- `validate/coverage.py`: `coverage_report(registry)` counts, per document, the tables extracted, validated, harmonized and pending. Nothing is dropped silently.
- `cli.py`: the `pypemex` command. Only `--version` and help for now.
- `sources/`, `extract/`, `normalize/`, `validate/`, `catalog/`: subpackages. Later phases fill them: download (`sources`), read PDF/Excel/XBRL (`extract`), unify units and periods (`normalize`), quality checks (`validate`), concepts (`catalog`).
- `calculations/`: optional metrics. Only a README and an empty `__init__.py` now. The core must never import it.

## `tests/` (run with `pytest`)

- `test_schema.py`: the unified format has the right columns and types, and bad tables are rejected.
- `test_manifest.py`: `sha256_file` gives the correct fingerprint for a small file created inside the test.
- `test_catalog.py`: the catalog loads, names are unique, labels are kept as published.
- `test_coverage.py`: the coverage counts are right.
- `test_cli.py`: the command prints its version and help.
- `test_architecture.py`: reads every `.py` file and fails if any module outside `calculations/` imports `calculations`. It also imports the core in a clean process and checks that `calculations` was not loaded.

## Daily commands

```bash
.venv\Scripts\python -m pytest          # run all tests
.venv\Scripts\python -m pypemex.cli     # show the command help
git status                              # see what changed
```
