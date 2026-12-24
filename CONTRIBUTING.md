# Contributing to pypemex

Thanks for helping. pypemex is an **unofficial** library; keep that in every text you write.

## Ground rules

- **Extract, do not decide.** Return what the source publishes, with the original label. A calculation belongs in `pypemex.calculations`, which the core never imports. `eval`, `exec` and `pandas.eval` are forbidden.
- **Evidence over assumption.** A claim about a source (format, coverage, licence) must be checked in the file or the page. If it was not checked, write "no evidence" instead of guessing.
- **No data in the repository.** Do not commit downloaded files (annexes, PDFs, BDI exports, the SEC JSON). Test fixtures must be small and public (`tests/fixtures/`).
- **No personal data.** No names or emails in code, tests, docs or fixtures. The SEC identity is read from the user's arguments or from the `PYPEMEX_NAME` and `PYPEMEX_EMAIL` environment variables, and is never stored or logged.
- **Polite downloads.** Keep the `User-Agent` `pypemex/<version>`, at most 1 request per second, a `HEAD` before every `GET`, and the cache plus `manifest.jsonl`.
- **No new dependency** without discussion (for example OCR).
- Documentation and code comments are in English.

## Setup

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
```

On Linux or macOS use `.venv/bin/python`.

## Tests

- `pytest` runs offline. Tests that download are marked `network` and run only with `PYPEMEX_RUN_NETWORK=1`; the SEC ones also need `PYPEMEX_NAME` and `PYPEMEX_EMAIL`.
- A new mapper needs a test on a small fixture. A new concept needs the table title and the row label it is found by.
- Run the whole suite before opening a pull request.

## Pull requests

- One topic per pull request, with a clear title.
- Say which source the change touches and how you checked it against the source.
- Update `CHANGELOG.md` and the relevant page in `docs/`.
- A change that alters what the library returns by default (years, concepts, versions) is called out explicitly in the description.

## Reporting a problem with the data

Open an issue with the function you called, the document name and the cell or table. Do not paste large pieces of the source files.
