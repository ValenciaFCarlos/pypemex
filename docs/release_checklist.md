# Release checklist for 0.1.0

Status on 2026-12-25 (F32): the code, the documentation and the monitoring workflow are ready and the clean-install test and the wheel review were repeated. **Nothing has been published** and none of the steps marked **Carlos** or **Code (future mission)** has been run. Who does each step is written in bold.

## Done

- [x] Version 0.1.0 in `pyproject.toml` and `pypemex.__version__`; PyPI metadata (description, classifiers, keywords, URLs).
- [x] Clean-install test from a new virtual environment, README examples run (F26, repeated in F32).
- [x] Wheel built and inspected: no `fase0`, `insumos`, `.cache`, `examples`, PDF, spreadsheet or email inside (F26, repeated in F32).
- [x] README (coverage, depth and known limitations with the figures of F31), CONTRIBUTING, CHANGELOG, `docs/data_licenses.md` (reserve publications added), `docs/maintenance.md`.
- [x] `.github/workflows/watch.yml` written, with no secret value in the repository.
- [x] The five reserve PDF read in F31 were deleted from the local cache (F32); their URL and SHA-256 stay in `docs/control_figures.md`.

## Steps, in order

### A. Accounts and secrets (Carlos, no code needed)

1. **Carlos:** two-factor authentication on GitHub. GitHub's limit for the account is **2027-01-18**.
2. **Carlos:** create a PyPI account and a TestPyPI account, each with two-factor authentication. Prefer a project-scoped API token, or trusted publishing from GitHub Actions, over a password.
3. **Carlos:** create the repository secrets `PYPEMEX_NAME` and `PYPEMEX_EMAIL` (Settings, Secrets and variables, Actions). They are the identity sent to the SEC by the monitoring workflow. Never write them in the repository.

### B. Decision on the demo (Carlos)

4. **Carlos:** `examples/replica_web/`. Decision already taken: keep the code, **remove `data.json` and `data.js`** (figures derived from Pemex data; the Pemex terms restrict republishing, see `docs/data_licenses.md`) **before the repository is made public**; decide again when the page is finished. Nothing has been removed yet and the folder is not touched by this checklist.

### C. History rewrite (Code, future mission approved by Carlos)

5. **Code:** work on a **copy** of the repository, never on the original. `git filter-repo` with a mailmap that maps the personal email of the 19 earliest commits to the noreply address; the same pass removes `examples/replica_web/data.json` and `data.js` from the whole history if step 4 stands. `fase0/` and `insumos/` are ignored by git and stay out of the copy.
6. **Code:** review the result on the copy: `git log --format='%ae %ce' | sort -u` shows only noreply; a search of every blob in history finds no email address and no `data.json` / `data.js`; the tests pass; the file tree matches the original except for the removed files.
7. **Carlos:** look at the report of step 6 and approve before anything replaces the private repository (the rewrite changes every commit id and needs a force push).

### D. Package (Code, future mission; uploads need Carlos's tokens)

8. **Code:** build in a clean environment (`python -m pip install build`, then `python -m build`) and check the wheel and the sdist again (list below). Check that the name `pypemex` is still free on PyPI that day (it was never reserved).
9. **Code, with the token of Carlos:** upload to **TestPyPI first** (`twine upload --repository testpypi dist/*`), create a new virtual environment, install with `--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ pypemex` and run the README examples.
10. **Carlos:** make the repository **public** (Settings, Danger zone), only after steps 4 to 7; then check branch protection, secret scanning and Actions permissions.
11. **Carlos:** upload to PyPI, tag `v0.1.0`, create the GitHub release with the CHANGELOG entry.
12. **Code:** after the release, put the real date in the CHANGELOG, bump to the next development version and replace the README line "Not published to PyPI yet".

### Check of the package (repeat before every upload)

- List the wheel and the sdist: only `pypemex/` code, metadata and `LICENSE`.
- No `fase0`, `insumos`, `.cache`, `examples`, downloaded `.xls`, `.xlsx` or `.pdf`.
- Literal search of the contents for any email address.
- The sdist may include `tests/`; check that the fixtures are small public data.

## Decisions already taken (do not reopen)

English only; "not official" notice; attribution "proporcionada por PEMEX" / "provided by PEMEX"; no consent requested from Pemex; MIT licence; no "the first" or "the most complete" without qualification (the allowed sentence is in the README); commits with the noreply address.
