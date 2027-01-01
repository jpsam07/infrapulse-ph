# First impression fixes receipt (2027-01-02)

> Source: `web/e2e/app.spec.ts` on a local site build with the live site's data files
> Collected: 2027-01-02
> Published: 2027-01-02

- The Story heading reads "39% of flood-control spending went to projects costing PHP 75M to 100M". The share comes from `eda.json`: PHP 211.11B of PHP 547.6B.
- `og:image` and `twitter:image` use the full address of `og-image.png` on the live site.
- The new and changed tests failed before the fix. After it, 22 browser tests passed, desktop and mobile.

## Not run

CI, and a link preview on a real sharing site.
