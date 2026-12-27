# Tests against reference data (optional)

Three groups of tests compare the library with files that an earlier project downloaded by hand from the official sources. Those files are not in the repository (Pemex terms restrict republishing, see `data_licenses.md`), so the tests are skipped with a message unless you point them to a copy.

Set `PYPEMEX_REFERENCE_DIR` to the folder that holds the reference data, with this layout:

```
<PYPEMEX_REFERENCE_DIR>/
    datos_originales/producción/*_<code>_*.csv        # BDI tables (tests/test_pemex_bdi.py)
    datos_originales/renta petrolera/Cuenta_Publica_2011_Actual.csv   # SHCP (tests/test_shcp.py)
    trabajo/tablas_limpias/shcp_anual_2019_2025.csv        # SHCP annual table (tests/test_shcp.py)
```

```bash
# Linux / macOS
PYPEMEX_REFERENCE_DIR=/path/to/reference python -m pytest tests/test_pemex_bdi.py tests/test_shcp.py
```

```powershell
# Windows PowerShell
$env:PYPEMEX_REFERENCE_DIR = "C:\path\to\reference"; python -m pytest tests/test_pemex_bdi.py tests/test_shcp.py
```

Without the variable (or when a file is missing) each of these tests is reported as skipped, with the reason. Nothing else depends on it.

## Result of the last run (F40)

Run against the maintainer's local copy of the reference dataset (the ten files below), in a temporary virtual environment with the project and its declared dependencies (Python 3.14, pandas 3.1, pytest 9.2):

| Test | Result |
|---|---|
| `tests/test_pemex_bdi.py::test_the_excerpts_agree_with_the_whole_old_files` (8 tables: INDI01, 04, 05, 06, 07, 08, 09, 12) | 8 passed |
| `tests/test_shcp.py::test_annual_sums_equal_the_old_projects_table_2019_2025` | passed |
| `tests/test_shcp.py::test_every_cell_of_the_fixture_equals_the_old_projects_full_file` | passed |

So the committed excerpts equal the same cells of the whole hand-downloaded BDI files, the 35 annual SHCP sums equal the earlier table, and the 564 SHCP fixture cells equal the whole Cuenta Pública file. No test was changed to make it pass.

Files used (size in bytes; each copy was compared by SHA256 with its original, 10 of 10 identical):

| File | Bytes |
|---|---|
| `datos_originales/producción/*_INDI01_*.csv` | 3,123 |
| `datos_originales/producción/*_INDI04_*.csv` | 2,672 |
| `datos_originales/producción/*_INDI05_*.csv` | 2,780 |
| `datos_originales/producción/*_INDI06_*.csv` | 2,711 |
| `datos_originales/producción/*_INDI07_*.csv` | 1,966 |
| `datos_originales/producción/*_INDI08_*.csv` | 1,825 |
| `datos_originales/producción/*_INDI09_*.csv` | 1,691 |
| `datos_originales/producción/*_INDI12_*.csv` | 2,166 |
| `datos_originales/renta petrolera/Cuenta_Publica_2011_Actual.csv` | 140,505,067 |
| `trabajo/tablas_limpias/shcp_anual_2019_2025.csv` | 4,518 |

## Repeating it

1. Copy those ten files from the maintainer's local copy of the reference dataset into `.reference_data/` at the root of the repository, keeping the layout above. The folder is listed in `.gitignore` (`git check-ignore .reference_data/x` must print the rule) and is not part of the wheel or the sdist: it is derived from Pemex data and must never be committed.
2. In a temporary virtual environment: `pip install -e ".[dev]"`.
3. Point the variable to the folder and run only the ten tests:

```powershell
$env:PYPEMEX_REFERENCE_DIR = "$PWD\.reference_data"
python -m pytest tests/test_pemex_bdi.py::test_the_excerpts_agree_with_the_whole_old_files tests/test_shcp.py::test_annual_sums_equal_the_old_projects_table_2019_2025 tests/test_shcp.py::test_every_cell_of_the_fixture_equals_the_old_projects_full_file -v
```

Expected: `10 passed`. Delete the temporary environment afterwards.
