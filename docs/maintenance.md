# Maintenance

pypemex reads files that Pemex, the SEC and the SHCP can change without notice. This page says what is checked, when, and who decides what.

## Automatic watch

`.github/workflows/watch.yml` runs once a month (day 1, 06:17 UTC) and on demand (Actions > watch > Run workflow). It runs the whole suite with `PYPEMEX_RUN_NETWORK=1`, so the tests that download real files run too.

- The SEC identity comes from the repository secrets `PYPEMEX_NAME` and `PYPEMEX_EMAIL`, created by the owner. If they are missing the job fails with a clear message. No value is written in the repository.
- If a test fails, the job waits two minutes and reruns **only the failed tests once** (a site can be down for a moment). The job turns red only if they fail again.
- A red run means: either a site changed, or a site was down for longer than the retry. Look at the log before assuming a change.

The default workflow `tests.yml` runs offline on every push.

## Every quarter (after Pemex publishes a quarterly report)

Pemex publishes the quarterly annexes about five weeks after quarter end; the audited annual one around April.

1. Run the watch workflow by hand, or locally: `PYPEMEX_RUN_NETWORK=1 python -m pytest -q`.
2. Check `pm.pemex_annexes_coverage_report()` for the new annex: sheets read, tables mapped, tables not mapped. New unmapped titles are the signal that a layout changed.
3. Check `pm.pemex_annexes_year_shifts()` for the new annex (some annexes print years one off from their data; these rows carry a note).
4. Compare the control figures of the new annex with the known ones (`docs/control_figures.md`) and list new differences in `docs/known_differences.md`. Differences are listed, never reconciled.
5. SEC: check that `companyfacts` has the latest 20-F or 6-K, and `pm.edgar_coverage_report()` for new unmapped tags. When the 20-F of a new fiscal year carries statements, the annual year appears; until then the coverage report says so.
6. BDI and SHCP: run `pm.shcp_update_status()` and the BDI tests; look for a changed export format or a changed file name.
7. Audited PDFs: when the annual PDF for a new year appears, check that the readers still find their tables (`pm.pemex_statements_raw_coverage()`).
8. Re-read the licence pages in `docs/data_licenses.md` once a year, or when a source changes its site. Update the date of the check.

## Deciding on a new version

- **Patch (0.1.x):** a fix that changes no default output, or a source change that needed a small fix to keep the same output.
- **Minor (0.x.0, while major is 0):** new sources, new concepts, new default years, or any change in what `pm.financials()` returns by default. The CHANGELOG says what changed in the output.
- **Major:** reserved for 1.0, when the interface is declared stable.
- Every release: CHANGELOG entry, coverage figures refreshed (`pm.coverage()` and `docs/coverage_by_cells.md`), the offline suite green, the suite with network green, the wheel inspected (`docs/release_checklist.md`).

## What needs the maintainer's approval

- Publishing anything: a release, a tag, making the repository public, uploading to TestPyPI or PyPI.
- Accounts, tokens, two-factor authentication, repository secrets and any change of repository settings.
- Rewriting history (`git filter-repo`) and force pushes.
- Contacting Pemex or any source owner for consent.
- Adding a source, adding a dependency (for example OCR), or changing what a default returns.
- Anything that stores or sends the SEC identity anywhere new.
- Deleting a published version or changing the licence.

What does not need approval: fixing a mapper, adding a test or a fixture, refreshing documentation figures, and running the suite.

## Catalog, README figures and how to regenerate them

The figures of the README ("What you get", "What data you get, by topic") and the whole of `docs/catalog.md` are generated; nothing in them is typed by hand. `tools/build_catalog.py` reads `docs/catalog_snapshot.json` (names, units, years, sources, control type and counts, **no figures of Pemex**) and `docs/catalog_highlights.json` (the groups of the by-topic list: each label with the rules that pick its real series, and the topic of the SEC and PDF series).

- After editing the highlights, or after refreshing the snapshot, rewrite the README block and the catalog: `python tools/build_catalog.py render`. `python tools/build_catalog.py check` only compares and exits 1 if they differ.
- To refresh the snapshot from the library (every quarter, after Pemex publishes, and before a release): download the data (see "Every quarter" above) and run `python tools/build_catalog.py snapshot --cache-dir <cache folder>`, then `render`. It takes a few minutes: it runs `pm.coverage()`, `pm.coverage_by_topic()`, `pm.normalized_cells()`, `pm.homologation_controls()` and the mapped layers, and stops with a message if the series do not add up to the coverage (data points per source, split by control). The SEC is read from the cache; if the file is not there, run `pm.edgar_raw_facts(name=..., email=...)` once first.
- `tests/test_catalog_docs.py` runs offline on every push: it fails, and prints the command above, if the README block or the catalog differ from what the tool generates, if the snapshot holds anything but the allowed metadata fields or an email, or if a highlight label matches no series.
- A snapshot is a measurement of its date: a fresh download of the BDI can be incomplete (the library warns); do not regenerate from an incomplete cache.

## Concept pages

`docs/concepts.md`, `docs/concepts/<topic>.md` and the block "What is a series? What is a data point?" of the README are generated from the same snapshot by `tools/build_concepts.py` (`python tools/build_concepts.py render`; `check` reports what is out of date). `tests/test_concepts_docs.py` compares their numbers with `docs/catalog_snapshot.json`.
