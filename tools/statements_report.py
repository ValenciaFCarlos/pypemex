"""Coverage and second-reading report of the raw layer of the audited statements (what docs/statements_coverage.md holds).

    .venv\\Scripts\\python tools\\statements_report.py [--sample 20] [--cache .cache]

Prints Markdown. The second reader is ``pdftotext -layout`` (poppler, outside the library: it is not a dependency).
For a sample of pages of each PDF (evenly spaced among the pages that print figures) it compares the formatted
amounts of the raw layer with those of ``pdftotext`` on the same page, counted as multisets and written without
``$``, parentheses, sign or ``%``. Whatever does not match is reported, not forced.
"""
from __future__ import annotations

import argparse
import re
import subprocess
from collections import Counter
from pathlib import Path

from pypemex.extract.pemex_statement_raw import figures_in, read_raw_pdf
from pypemex.sources.pemex_statements import list_statements

_KEY = re.compile(r"[\d,.]+")


def key(token: str) -> str:
    return _KEY.search(token).group(0)


def pdftotext_page(pdf: Path, page: int) -> str:
    out = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(page), "-l", str(page), str(pdf), "-"],
                         capture_output=True, check=True)
    return out.stdout.decode("utf-8", errors="replace")


def sample_pages(raw, count: int) -> list[int]:
    pages = [p.page for p in raw.pages if p.figures]
    if len(pages) <= count:
        return pages
    return [pages[round(i * (len(pages) - 1) / (count - 1))] for i in range(count)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=20)
    parser.add_argument("--cache", default=".cache")
    args = parser.parse_args()
    links = {link.year: link for link in list_statements(args.cache)}
    coverage, second, lost_rows, worst = [], [], [], []
    for year in range(2018, 2026):
        link = links[year]
        pdf = Path(args.cache) / "pemex_statements" / f"{year}_{link.filename}"
        raw = read_raw_pdf(pdf)
        figures = sum(p.figures for p in raw.pages)
        inside = sum(p.figures_in_tables for p in raw.pages)
        coverage.append((year, link.filename, len(raw.pages), sum(1 for p in raw.pages if p.tables),
                         sum(p.tables for p in raw.pages), len(raw.cells), figures, inside,
                         sum(1 for p in raw.pages if p.figures > p.figures_in_tables),
                         sum(1 for p in raw.pages if p.figures and not p.tables)))
        by_page = {}
        for c in raw.cells:
            by_page.setdefault(c.page, Counter()).update(key(f) for f in figures_in(c.text))
        a_total = b_total = both = b_in_page = 0
        for page in sample_pages(raw, args.sample):
            a = by_page.get(page, Counter())
            b = Counter(key(f) for f in figures_in(pdftotext_page(pdf, page)))
            matched = sum((a & b).values())
            both += matched
            a_total += sum(a.values())
            b_total += sum(b.values())
            worst.append((year, page, sum(a.values()), sum(b.values()), matched))
        second.append((year, len(sample_pages(raw, args.sample)), a_total, b_total, both))
        lost_rows += [(year, p.page, line) for p in raw.pages for line in p.lost]
    print("## Coverage\n")
    print("| Year | File | Pages | Pages with tables | Tables | Cells | Figures printed | Figures in tables | Not in a table | Pages with figures not in a table | Pages with figures and no table |")
    print("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for y, f, pg, pt, t, c, fig, ins, pl, pn in coverage:
        print(f"| {y} | {f} | {pg} | {pt} | {t:,} | {c:,} | {fig:,} | {ins:,} | {fig - ins:,} ({(fig - ins) / fig:.1%}) | {pl} | {pn} |")
    tot = [sum(r[i] for r in coverage) for i in range(2, 10)]
    print(f"| **All** | | {tot[0]} | {tot[1]} | {tot[2]:,} | {tot[3]:,} | {tot[4]:,} | {tot[5]:,} | {tot[4] - tot[5]:,} ({(tot[4] - tot[5]) / tot[4]:.1%}) | {tot[6]} | {tot[7]} |")
    print("\n## Second reading (pdftotext)\n")
    print("| Year | Pages sampled | Figures in raw tables | Figures in pdftotext | Found in both | % of raw found by pdftotext | % of pdftotext found in raw tables |")
    print("|---:|---:|---:|---:|---:|---:|---:|")
    for y, n, a, b, m in second:
        print(f"| {y} | {n} | {a:,} | {b:,} | {m:,} | {m / a:.1%} | {m / b:.1%} |")
    A, B, M = (sum(r[i] for r in second) for i in (2, 3, 4))
    print(f"| **All** | {sum(r[1] for r in second)} | {A:,} | {B:,} | {M:,} | {M / A:.1%} | {M / B:.1%} |")
    print("\n## Pages of the sample where the two readings differ most\n")
    print("| Year | Page | Raw | pdftotext | Both |\n|---:|---:|---:|---:|---:|")
    for y, p, a, b, m in sorted(worst, key=lambda r: -(max(r[2], r[3]) - r[4]))[:12]:
        print(f"| {y} | {p} | {a} | {b} | {m} |")
    print("\n## Lines with figures outside every table (sample)\n")
    for y, p, line in lost_rows[:: max(1, len(lost_rows) // 25)][:25]:
        print(f"- {y} p.{p}: {line[:150]}")


if __name__ == "__main__":
    main()
