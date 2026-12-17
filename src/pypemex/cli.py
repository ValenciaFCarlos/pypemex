"""Command-line entry point. Skeleton: no commands yet."""
from __future__ import annotations

import argparse

from pypemex import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pypemex",
        description="Extracts public Pemex data. Not official; not affiliated with Petróleos Mexicanos.",
    )
    parser.add_argument("--version", action="version", version=f"pypemex {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
