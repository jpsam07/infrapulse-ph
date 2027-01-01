# Unfinished contracts release receipt (2027-01-01)

> Source: GitHub Actions runs 53139581642 (Pages) and 53139581562 (CI) on `main`, and local checks on the same code
> Collected: 2027-01-01
> Published: 2027-01-01

- PR 18 merged into `dev`, and PR 19 merged into `main` as `ca9c05e`. The files on `main` are identical to those of `e9be22b`, the last commit of the feature branch.
- On GitHub, the Pages workflow passed its 20 browser tests and deployed the site. CI passed its Python and Dagster tests, and `check_stack.sh` PASSED in the containers.
- The live site returned HTTP 200 for the Unfinished view's script and for `data/unfinished.json`.
- In a desktop browser, the live Unfinished view loaded without console errors. It showed 6,723 ongoing contracts, 4,090 of them past their original due date.
- On a Mac, `make verify` passed on the released code: 185 Python tests passed, and strict spec validation passed 11 of 11.
- Before this release, the Pages workflow was started by hand on `main` (run 53117202699). It passed, found no change, and reused the site.

## Not run

- The Pages workflow on its Monday timer.
- The browser tests and `check_stack.sh` were not repeated on a Mac after the merge. Earlier runs there passed. Since that browser run, only the text of one diagram page changed in `web/`.
