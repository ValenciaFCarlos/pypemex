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
