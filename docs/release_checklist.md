# Release checklist for 0.1.0

Status on 2026-12-26 (F36; the flow of steps 5-7 changed in F36): the code, the documentation and the monitoring workflow are ready and the clean-install test and the wheel review were repeated. **Nothing has been published** and none of the maintainer steps below has been run. The steps are written for whoever maintains the project.

## Done

- [x] Version 0.1.0 in `pyproject.toml` and `pypemex.__version__`; PyPI metadata (description, classifiers, keywords, URLs).
- [x] Clean-install test from a new virtual environment, README examples run (F26, repeated in F32).
- [x] Wheel built and inspected: no local working folders, `.cache`, `examples`, PDF, spreadsheet or email inside (F26, repeated in F32).
- [x] README (coverage, depth and known limitations with the figures of F31), CONTRIBUTING, CHANGELOG, `docs/data_licenses.md` (reserve publications added), `docs/maintenance.md`.
- [x] `.github/workflows/watch.yml` written, with no secret value in the repository.
- [x] The five reserve PDF read in F31 were deleted from the local cache (F32); their URL and SHA-256 stay in `docs/control_figures.md`.

## Steps, in order

### A. Accounts (maintainer, no code needed)

1. **Maintainer:** two-factor authentication on GitHub **before 2027-01-18** (GitHub's limit for the account).
2. **Maintainer:** create a PyPI account and a TestPyPI account, each with two-factor authentication (PyPI too). Prefer a project-scoped API token, or trusted publishing from GitHub Actions, over a password.

### B. Decision on the demo (taken)

3. `examples/replica_web/`: keep the code, `control_figures.json` and the vendored Chart.js; **`data.json`, `data.js` and `screenshot_page1.jpg` are removed from the whole history** of the clean copy (figures derived from Pemex data; the Pemex terms restrict republishing, see `docs/data_licenses.md`). The data are regenerated with `build_data.py` (`docs/replica_web.md`); the tests that need them are skipped with a message when they are missing.

### C. Clean copy and new repository (the copy was prepared in F35-F36; the maintainer does the rest)

4. **Done (F36):** `pypemex_final` is a copy of the history with the personal email of the 19 earliest commits mapped to the noreply address and the three files above removed from every commit, plus one commit with the documentation. Nothing was pushed and no remote is configured in the copy.
5. **Maintainer:** rename the current repository on GitHub (it stays as a **private backup**; do not delete it).
6. **Maintainer:** create a **new, empty, private** repository with the original name. Do not add a README, licence or `.gitignore` from the web form.
7. **Maintainer:** add the remote to `pypemex_final` and push the clean copy to the new repository (the history is new, so there is nothing to force over).
8. **Maintainer:** recreate the repository secrets `PYPEMEX_NAME` and `PYPEMEX_EMAIL` in the **new** repository (Settings, Secrets and variables, Actions): secrets do not travel with a rename or a push. They are the identity sent to the SEC by the monitoring workflow. Never write them in the repository. Run the workflow once by hand to see it works.

### D. Package (build can be scripted; uploads need the maintainer's tokens)

9. **Maintainer:** build in a clean environment (`python -m pip install build`, then `python -m build`) and check the wheel and the sdist again (list below). Check that the name `pypemex` is still free on PyPI that day (it was never reserved).
10. **Maintainer, with the account token:** upload to **TestPyPI first** (`twine upload --repository testpypi dist/*`), create a new virtual environment, install with `--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ pypemex` and run the README examples.
11. **Maintainer:** make the repository **public** (Settings, Danger zone), only after steps 4 to 8 and a TestPyPI install that works; then check branch protection, secret scanning and Actions permissions.
12. **Maintainer:** upload to PyPI, tag `v0.1.0`, create the GitHub release with the CHANGELOG entry.
13. **Maintainer:** after the release, put the real date in the CHANGELOG, bump to the next development version and replace the README line "Not published to PyPI yet".
14. **Maintainer:** after the release, change the install line of `assets/terminal.svg` (it shows `pip install git+https://github.com/ValenciaFCarlos/pypemex`) to `pip install pypemex`: edit `terminal_lines()` in `tools/build_assets.py`, run `python tools/build_assets.py render`, and update the matching check of `tests/test_readme_assets.py` (the PyPI-honesty test of the README) at the same time.

### Check of the package (repeat before every upload)

- List the wheel and the sdist: only `pypemex/` code, metadata and `LICENSE`.
- No local working folders, `.cache`, `examples`, downloaded `.xls`, `.xlsx` or `.pdf`.
- Literal search of the contents for any email address.
- The sdist may include `tests/`; check that the fixtures are small public data.

## Decisions already taken (do not reopen)

English only; "not official" notice; attribution "proporcionada por PEMEX" / "provided by PEMEX"; no consent requested from Pemex; MIT licence; no "the first" or "the most complete" without qualification (the allowed sentence is in the README); commits with the noreply address.
