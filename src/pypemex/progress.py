"""Visible progress for the long functions (downloads and PDF reads): one line per step on stderr, mutable by a flag."""
from __future__ import annotations

import sys
from collections.abc import Callable


def reporter(label: str, total: int, enabled: bool = True) -> Callable[[int, str], None]:
    """``step(done, detail)`` prints ``"<label> 12/136 <detail>"`` to stderr; it prints nothing if ``enabled`` is False."""
    def step(done: int, detail: str = "") -> None:
        if enabled:
            print(f"{label} {done}/{total}" + (f" {detail}" if detail else ""), file=sys.stderr, flush=True)

    return step
