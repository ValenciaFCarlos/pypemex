"""F33: per-table comparison of BDI cell counts between the repository cache and fresh downloads.

Input: the ``pemex_bdi_coverage`` frames saved as CSV (columns code, cells, rows, status, reason). Usage:
``python tools/f33_compare.py base.csv run1.csv [run2.csv ...]``. Prints, for every code (one row per distinct code),
the cells of each frame and the difference of each run against the first; then only the codes that differ, with
the reason the library gave.
"""
import sys

import pandas as pd


def load(path):
    return pd.read_csv(path).drop_duplicates("code").set_index("code")


def main(paths):
    frames = [load(p) for p in paths]
    names = ["base"] + [f"run{i}" for i in range(1, len(frames))]
    table = pd.DataFrame({n: f["cells"] for n, f in zip(names, frames, strict=True)}).fillna(0).astype(int)
    for n in names[1:]:
        table[f"diff_{n}"] = table[n] - table["base"]
    print("TOTAL cells:", {n: int(table[n].sum()) for n in names}, {f"diff_{n}": int(table[f'diff_{n}'].sum()) for n in names[1:]})
    print("status:", {n: f["status"].value_counts().to_dict() for n, f in zip(names, frames, strict=True)})
    pd.set_option("display.width", 200, "display.max_rows", 500)
    print("\nALL CODES\n" + table.to_string())
    differing = table[(table[[c for c in table if c.startswith("diff_")]] != 0).any(axis=1)]
    print("\nCODES THAT DIFFER\n" + (differing.to_string() if len(differing) else "(none)"))
    for n, f in zip(names[1:], frames[1:], strict=True):
        for code in differing.index:
            if table.loc[code, f"diff_{n}"] != 0:
                print(f"\n{n} {code}: status {f.loc[code, 'status']}; {str(f.loc[code, 'reason'])[:400]}")


if __name__ == "__main__":
    main(sys.argv[1:])
