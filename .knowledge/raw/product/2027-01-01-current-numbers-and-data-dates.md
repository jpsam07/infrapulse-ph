# Current numbers and data dates receipt (2027-01-01)

> Source: `web/e2e/app.spec.ts` and a page scan on two local site builds
> Collected: 2027-01-01
> Published: 2027-01-01

## Browser tests

| Site build | Tests | Result |
|---|---|---|
| `dev` code after Phases 0 to 3, full data, before any site change | 8 | 8 passed |
| New tests on the old pages, subset of 3,289 real rows, desktop only | 7 | 4 failed: typed-in totals, and no data dates |
| New pages, same subset | 14 | 14 passed |
| New pages, full data (9,855 rows) | 14 | 14 passed |

The subset kept every third row and all rows of the five featured contracts. The tests were the same for both builds. They include WCAG 2.2 AA checks of the 14-day warning in light and dark themes.

## Page scan on the subset

A script collected the text and labels of the Story (every chapter and chart view), Overview, Data Quality, and ML & AI Lab tabs and the notebook, and looked for numbers that occur only in the full data. The matches were coincidences, source code, or saved model and search evaluations. The search benchmark still reads 9,698 contracts, because that is the size of the saved benchmark.

## PSGC mismatches by reported region

| Reported region | Province belongs to BARMM | Count |
|---|---|---|
| Region IV-B | No | 32 |
| Region IX | Yes | 13 |
| Region X | Yes | 13 |
| Region XI | No | 1 |
| Region III | No | 1 |

The pages had said 33 for Region IV-B. The published list had also been cut to 12 patterns, which hid one row.

## Not changed

The architecture diagrams under `web/public/diagrams/` still show 9,855 rows and a 9,698 contract corpus.
