"""Capture the real output shown in ``assets/terminal.svg`` into ``docs/terminal_capture.json`` (needs the network once).

It runs the very calls the picture prints, with the annexes only and a throw-away cache folder, and stores the column
names and the coverage counts: structure only, no row with a figure. ``tools/build_assets.py`` draws the picture from
that file, so the picture never shows text that was not printed by a real run.

    python tools/capture_terminal.py            # cache folder .cache_f47 (ignored by git)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "terminal_capture.json"
CACHE = ".cache_f47"
COVERAGE_COLUMNS = ["scope", "cells", "homologated", "percent"]


def main() -> int:
    sys.path.insert(0, str(ROOT / "src"))
    import pypemex as pm

    df = pm.financials(sources=["pemex_annexes"], cache_dir=CACHE)
    cov = pm.coverage(sources=["pemex_annexes"], cache_dir=CACHE)
    capture = {"cache_dir": CACHE, "columns": df.columns.tolist(), "coverage_columns": COVERAGE_COLUMNS,
               "coverage_output": str(cov[COVERAGE_COLUMNS].head(3))}
    OUT.write_text(json.dumps(capture, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
