"""Export every version of every source of the cache to Parquet (zstd), plus a manifest, and check the round trip.

Run from the repository root (needs ``pyarrow``, which the library itself does not)::

    python tools/export_warehouse.py --out DIR                  # one Parquet per source, combined.parquet, manifest.json
    python tools/export_warehouse.py --out DIR --verify         # also: read it back and compare with what the library returns
    python tools/export_warehouse.py --out DIR --sources sec shcp --cache-dir .cache

The tables are built from the cache only (the process refuses every network connection) and WITHOUT the
``version_policy="latest"`` filter: all presentations stay, with their ``version`` column. ``--out`` must be outside the
repository: the Parquet files hold Pemex figures and are never committed. ``--verify`` writes ``verify.json`` next to them.

``--verify`` rebuilds each source the way the library returns it today (``financials()`` for the annexes,
``normalize_facts`` for the SEC file, the BDI/PDF/SHCP functions, which have no version policy), reads the Parquet
file back, applies the library's own ``select_versions`` ("latest") where the
source has a policy, and converts the text columns of both sides to ``string[python]`` one by one (``to_python_strings``, no global option) and compares with ``pandas.testing.assert_frame_equal`` (strict).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

import pypemex as pm  # noqa: E402
from pypemex import api  # noqa: E402
from pypemex.extract.edgar import extract_facts  # noqa: E402
from pypemex.normalize import edgar as edgar_normalize  # noqa: E402
from pypemex.normalize import pemex_annexes as annexes_normalize  # noqa: E402
from pypemex.schema import COLUMNS, make_frame  # noqa: E402
from pypemex.sources.edgar import companyfacts_path, load_companyfacts  # noqa: E402
from pypemex.sources.pemex_annexes import resolve_cache  # noqa: E402
from pypemex.sources.shcp import SHCP_MAPPED_KEYS  # noqa: E402

COMBINED = "combined"
NETWORK_ATTEMPTS: list[str] = []


def block_network() -> None:
    """Make every connection attempt fail and be recorded in ``NETWORK_ATTEMPTS``: this tool reads the cache only."""
    def refuse(name):
        def blocked(*args, **kwargs):
            NETWORK_ATTEMPTS.append(name)
            raise RuntimeError(f"network blocked by export_warehouse ({name})")
        return blocked
    socket.socket.connect = refuse("connect")
    socket.create_connection = refuse("create_connection")
    socket.getaddrinfo = refuse("getaddrinfo")


def schema_version() -> str:
    """Readable id of the unified long format: the number of columns and a short hash of their names and dtypes."""
    spec = ",".join(f"{c}:{t}" for c, t in make_frame().dtypes.astype(str).items())
    return f"unified-long-{len(COLUMNS)}c-{hashlib.sha256(spec.encode()).hexdigest()[:8]}"


# --- the tables, as the library builds them today ------------------------------------------------------------------------
# Each source has ``(version_policy) -> DataFrame``; ``"all"`` keeps every presentation, ``"latest"`` is the library default.

def _sec(cache: Path, policy: str) -> pd.DataFrame:
    raw = extract_facts(load_companyfacts(companyfacts_path(cache)))
    return edgar_normalize.normalize_facts(raw, version_policy=policy, downloaded=api._sec_download_date(cache))


def _annexes(cache: Path, policy: str) -> pd.DataFrame:
    return pm.financials(sources=["pemex_annexes"], version_policy=policy, cache_dir=cache)


def _bdi(cache: Path, policy: str) -> pd.DataFrame:       # no version policy: one document per table
    return api._bdi_mapped(list(api.ALL_MAPPED_BDI_TABLES), api.pemex_bdi_raw_cells(cache_dir=cache), cache, False)


def _statements(cache: Path, policy: str) -> pd.DataFrame:  # no version policy
    return pd.concat([pm.pemex_statement_tables(cache_dir=cache), pm.pemex_debt_maturity_horizon(cache_dir=cache)],
                     ignore_index=True)


def _shcp(cache: Path, policy: str) -> pd.DataFrame:      # no version policy
    return pm.shcp_table(keys=list(SHCP_MAPPED_KEYS), cache_dir=cache)   # every mapped series, as the catalog counts them


SOURCES = {"sec": _sec, "pemex_annexes": _annexes, "pemex_bdi": _bdi, "pemex_statements": _statements, "shcp": _shcp}
# The library's own "latest" selection on rows that hold every version; absent where the source has no policy.
POLICIES = {"sec": edgar_normalize.select_versions, "pemex_annexes": annexes_normalize.select_versions}


def _quiet(call):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return call()


# --- export ---------------------------------------------------------------------------------------------------------------

def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    frame.to_parquet(path, engine="pyarrow", compression="zstd", index=False)


def describe(frame: pd.DataFrame, path: Path, generated: str) -> dict:
    newest = frame["cutoff_date"].max() if len(frame) else pd.NaT
    entry = {"file": path.name, "sha256": sha256_of(path), "bytes": path.stat().st_size, "rows": int(len(frame)),
             "latest_cutoff_date": None if pd.isna(newest) else newest.date().isoformat(),
             "rows_without_cutoff_date": int(frame["cutoff_date"].isna().sum()),
             "schema_version": schema_version(), "generated_at": generated, "pypemex_version": pm.__version__}
    return entry


def export(out: Path, cache: Path, names: list[str], generated: str | None = None) -> tuple[dict, dict]:
    """Write one Parquet per source and the combined one into ``out``; return the manifest and the frames written."""
    out.mkdir(parents=True, exist_ok=True)
    generated = generated or datetime.now(timezone.utc).isoformat(timespec="seconds")
    frames, sources, seconds = {}, {}, {}
    for name in names:
        started = time.perf_counter()
        frame = _quiet(lambda: SOURCES[name](cache, "all"))
        path = out / f"{name}.parquet"
        write_parquet(frame, path)
        frames[name] = frame
        sources[name] = describe(frame, path, generated)
        seconds[name] = round(time.perf_counter() - started, 1)
        print(f"{name}: {len(frame)} rows, {sources[name]['bytes']} bytes, {seconds[name]} s", flush=True)
    combined = pd.concat([frames[n][list(COLUMNS)] for n in names], ignore_index=True)
    path = out / f"{COMBINED}.parquet"
    write_parquet(combined, path)
    sources[COMBINED] = describe(combined, path, generated)
    manifest = {"generated_at": generated, "pypemex_version": pm.__version__, "pandas": pd.__version__,
                "pyarrow": __import__("pyarrow").__version__, "schema_version": schema_version(),
                "columns": list(COLUMNS), "version_policy": "all (every presentation kept)",
                "sources": sources}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "timings.json").write_text(json.dumps(seconds, indent=2) + "\n", encoding="utf-8")   # apart: it changes every run
    return manifest, frames


# --- verify ---------------------------------------------------------------------------------------------------------------

def to_python_strings(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """``frame`` with every text column converted, one by one, to ``string[python]``; also ``{column: "from -> to"}`` for the
    columns that changed dtype. Nothing global is set: only the columns of this frame are touched."""
    target = pd.StringDtype("python")
    out, changed = frame.copy(), {}
    for column in frame.columns:
        dtype = frame[column].dtype
        if isinstance(dtype, pd.StringDtype) or dtype == object:
            if dtype != target:
                changed[column] = f"{getattr(dtype, 'name', dtype)}[{getattr(dtype, 'storage', 'object')}] -> {target.name}[{target.storage}]"
            out[column] = frame[column].astype(target)
    return out, changed


def verify(out: Path, cache: Path, names: list[str]) -> dict:
    """Per source, ``PASS``/``FAIL`` of: exported -> read -> library's ``latest`` selection == the frame the library returns today.

    The text columns of both sides are converted to ``string[python]`` by ``to_python_strings`` after the selection."""
    report = {}
    for name in names:
        started = time.perf_counter()
        current = _quiet(lambda: SOURCES[name](cache, "latest"))
        read = pd.read_parquet(out / f"{name}.parquet", engine="pyarrow")
        select = POLICIES.get(name)
        chosen = select(read, "latest") if select else read
        if name == "pemex_annexes":
            chosen = chosen.astype(make_frame().dtypes.to_dict())      # financials() does this too
        chosen = chosen.reset_index(drop=True)
        current_text, changed_current = to_python_strings(current)
        chosen_text, changed_read = to_python_strings(chosen)
        series = lambda f: int(f.groupby(["concept", "unit", "currency"], dropna=False).ngroups)   # noqa: E731
        entry = {"rows_library": int(len(current)), "rows_exported": int(len(read)), "rows_after_latest": int(len(chosen)),
                 "series_all_versions": series(read), "series_after_latest": series(chosen),
                 "policy_function": f"{select.__module__}.select_versions" if select else "none (the source has no version policy)",
                 "text_columns_converted_library": changed_current, "text_columns_converted_parquet": changed_read,
                 "other_dtypes_equal": bool((current.dtypes.astype(str)[~current.columns.isin(changed_current)]
                                             == chosen.dtypes.astype(str)[~chosen.columns.isin(changed_read)]).all())}
        try:
            pd.testing.assert_frame_equal(current_text, chosen_text, check_dtype=True, check_exact=True)
            entry["identity"] = "PASS"
        except AssertionError as error:
            entry["identity"] = "FAIL"
            entry["detail"] = str(error)[:600]
        entry["seconds"] = round(time.perf_counter() - started, 1)
        report[name] = entry
        print(f"identity {name}: {entry['identity']} ({entry['seconds']} s)", flush=True)
    # the combined file is the per-source files one after the other
    combined = pd.read_parquet(out / f"{COMBINED}.parquet", engine="pyarrow")
    parts = [pd.read_parquet(out / f"{n}.parquet", engine="pyarrow")[list(COLUMNS)] for n in names]
    expected = pd.concat(parts, ignore_index=True)
    try:
        pd.testing.assert_frame_equal(combined, expected, check_exact=True)
        report[COMBINED] = {"identity": "PASS", "rows": int(len(combined))}
    except AssertionError as error:
        report[COMBINED] = {"identity": "FAIL", "detail": str(error)[:600]}
    print(f"identity {COMBINED}: {report[COMBINED]['identity']}", flush=True)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", required=True, type=Path, help="output folder; must be outside the repository")
    parser.add_argument("--cache-dir", type=Path, default=None, help="cache folder (default: the library's)")
    parser.add_argument("--sources", nargs="+", choices=sorted(SOURCES), default=sorted(SOURCES))
    parser.add_argument("--annex-quarterly-from", type=int, default=None,
                        help="first year of the quarterly annexes (library default 2025); every workbook of the range must be cached")
    parser.add_argument("--generated-at", default=None, help="value of generated_at (default: now); fix it to get identical manifests")
    parser.add_argument("--verify", action="store_true", help="read the Parquet back and compare with the library")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    if ROOT in (out, *out.parents):
        parser.error("--out is inside the repository; the exported figures must not be committed")
    for variable in ("PYPEMEX_NAME", "PYPEMEX_EMAIL"):
        os.environ.pop(variable, None)           # the SEC file is read from the cache; no identity is needed or used
    if args.annex_quarterly_from is not None:     # the same switch as build_catalog.py; the library default is not changed
        api.DEFAULT_QUARTERLY_FROM = args.annex_quarterly_from
    block_network()
    cache = resolve_cache(args.cache_dir)
    names = [n for n in SOURCES if n in args.sources]
    export(out, cache, names, args.generated_at)
    failed = False
    if args.verify:
        report = verify(out, cache, names)
        (out / "verify.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        failed = any(entry["identity"] != "PASS" for entry in report.values())
    print(f"network attempts: {len(NETWORK_ATTEMPTS)} {sorted(set(NETWORK_ATTEMPTS))}")
    return 1 if failed or NETWORK_ATTEMPTS else 0


if __name__ == "__main__":
    raise SystemExit(main())
