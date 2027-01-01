# Unfinished view receipt (2027-01-01)

> Source: `web/e2e/app.spec.ts` on local site builds with the pinned status file, and screenshots
> Collected: 2027-01-01
> Published: 2027-01-01

- 20 browser tests passed on the full data, desktop and mobile. 6 of them cover the new view, including WCAG 2.2 AA checks in light and dark themes, a missing file, and no request for the file until the view opens.
- Three deliberate breaks each failed the tests: the word "delayed", a removed limit, and a wrong count.
- The view shows 6,723 ongoing contracts and 4,090 past their original due date on 2025-10-27. Of these, 3,127 report less than 100% progress and 963 report 100%.
- `unfinished.json` lists 7,806 contracts. It is 2.4 MB, or 367 KB compressed.
- The source's `province` field holds an implementing office for 32,123 of 35,747 contracts, such as "Pangasinan 3rd DEO". The view calls it an office.
- Found on the way: provinces that tie on local HHI were exported in a random order. They now sort by name.

## Not run

The container check and CI. The Pages workflow does not check for the new file yet.
