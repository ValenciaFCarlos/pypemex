"""The core must never import pypemex.calculations."""
import ast
import subprocess
import sys
from pathlib import Path

import pypemex

PACKAGE_DIR = Path(pypemex.__file__).parent


def imports_calculations(source: str) -> bool:
    """True if the source imports a module or name called 'calculations'."""
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            if any("calculations" in alias.name.split(".") for alias in node.names):
                return True
        elif isinstance(node, ast.ImportFrom):
            if "calculations" in (node.module or "").split("."):
                return True
            if any(alias.name == "calculations" for alias in node.names):
                return True
    return False


def test_detector_catches_every_import_form():
    for snippet in [
        "import pypemex.calculations",
        "from pypemex.calculations import formula",
        "from pypemex import calculations",
        "from . import calculations",
        "from .calculations import x",
        "from ..calculations import x",
    ]:
        assert imports_calculations(snippet), snippet
    assert not imports_calculations("import pandas\nfrom pypemex import schema")


def test_no_module_outside_calculations_imports_calculations():
    offenders = []
    for path in PACKAGE_DIR.rglob("*.py"):
        if "calculations" in path.relative_to(PACKAGE_DIR).parts:
            continue
        if imports_calculations(path.read_text(encoding="utf-8")):
            offenders.append(str(path.relative_to(PACKAGE_DIR)))
    assert offenders == []


def test_importing_the_core_does_not_load_calculations():
    code = (
        "import sys, pypemex, pypemex.cli, pypemex.catalog, pypemex.validate, "
        "pypemex.sources, pypemex.extract, pypemex.normalize; "
        "print('pypemex.calculations' in sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "False"
