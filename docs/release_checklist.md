# Release checklist for 0.1.0

Status on 2026-12-24: the code, the documentation and the monitoring workflow are ready. **Nothing has been published.** Items marked **Carlos** need the owner (accounts, two-factor authentication, or a decision).

## Done (F26)

- [x] Version 0.1.0 in `pyproject.toml` and `pypemex.__version__`; PyPI metadata (description, classifiers, keywords, URLs).
- [x] Clean-install test from a new virtual environment; README examples run.
- [x] Wheel built and inspected: no `fase0`, `insumos`, `.cache`, `examples` or emails inside.
- [x] README, CONTRIBUTING, CHANGELOG, `docs/data_licenses.md`, `docs/maintenance.md`.
- [x] `.github/workflows/watch.yml` written, with no secret value in the repository.

## Pending

### Before the repository can be public

1. **Carlos: decide about `examples/replica_web/`.** It holds figures derived from the Pemex annexes (`data.json`, `data.js`, a screenshot). The Pemex terms restrict republishing (`docs/data_licenses.md`). Keep, shrink to a few figures, or remove from the public history. Decision of Carlos for now (F27): leave it as it is; **before the repository is made public: keep the code of `examples/replica_web/`, remove `data.json` and `data.js` (figures derived from Pemex data), and decide again when the page is finished.** Nothing was removed in F27.
2. **Carlos: history rewrite with `git filter-repo`.** The 19 earliest commits have a personal email as author and committer. `filter-repo` rewrites every commit id and needs a force push. Take a backup clone first, rewrite the authors with a mailmap to the noreply address, then re-check with `git log --format='%ae %ce' | sort -u` and with a search of every blob in history for any email address. The local folders `fase0/` and `insumos/` are ignored by git and must stay out. Do this after step 1, so the same rewrite removes the demo data if that is the decision.
3. **Carlos: two-factor authentication on GitHub**; when the repository goes public, check branch protection, secret scanning and Actions permissions.
4. **Carlos: create the repository secrets `PYPEMEX_NAME` and `PYPEMEX_EMAIL`** (Settings, Secrets and variables, Actions). They are the identity sent to the SEC by the monitoring workflow. Never write them in the repository.
5. **Carlos: make the repository public** (Settings, Danger zone), only after steps 1 and 2.

### PyPI

6. **Carlos: create a PyPI account and a TestPyPI account**, each with two-factor authentication. Prefer a project-scoped API token, or trusted publishing from GitHub Actions, over a password.
7. Build in a clean environment (`python -m pip install build`, then `python -m build`) and check the wheel and the sdist again (see below).
8. **Carlos: upload to TestPyPI first** (`twine upload --repository testpypi dist/*`), create a new virtual environment, install with `--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ pypemex` and run the README examples.
9. Check that the name `pypemex` is still free on PyPI on the day (it was not reserved).
10. **Carlos: upload to PyPI**, tag `v0.1.0`, create the GitHub release with the CHANGELOG entry.
11. After the release: put the real date in the CHANGELOG, bump to the next development version, and replace the README line "Not published to PyPI yet".

### Check of the package (repeat before every upload)

- List the wheel and the sdist: only `pypemex/` code, metadata and `LICENSE`.
- No `fase0`, `insumos`, `.cache`, `examples`, downloaded `.xls`, `.xlsx` or `.pdf`.
- Literal search of the contents for any email address.
- The sdist may include `tests/`; check that the fixtures are small public data.

### Decisions already taken (do not reopen)

English only; "not official" notice; attribution "proporcionada por PEMEX" / "provided by PEMEX"; no consent requested from Pemex; MIT licence; no "the first" or "the most complete" without qualification (the allowed sentence is in the README); commits with the noreply address.
