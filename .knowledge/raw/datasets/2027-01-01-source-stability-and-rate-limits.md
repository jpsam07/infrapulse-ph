# Source stability and rate limits receipt (2027-01-01)

> Source: live downloads from a cloud container, the live site's `data/summary.json`, and simulated failures on `dev` at 55170c0
> Collected: 2027-01-01
> Published: 2027-01-01

## Stability

The live site's manifest (2026-12-31 23:03 UTC, made by GitHub Actions) and two downloads from another machine (2027-01-01 07:25 and 07:50 UTC) had identical hashes:

| File | SHA-256 starts with | Records |
|---|---|---|
| `bettergov_flood_control.csv` | `92a448910212` | 9,855 |
| `psgc_regions.json` | `5a7e9191497c` | 17 |
| `psgc_provinces.json` | `8e8edfd4e8cc` | 81 |
| `open_meteo_daily.json` | `8d4c26a11ec7` | 11,688 |

The CSV has 9,698 contracts, a cost total of PHP 547,603,497,105.14, and a newest edit date of 2025-08-04.

## Rate limits

- A second download soon after the first got HTTP 429 from Open-Meteo on its first request. Its headers were not captured.
- A normal response had `X-RateLimit-Limit: 600.0`, `X-RateLimit-Window: 60`, `X-RateLimit-Cost: 31.307142`, and `X-RateLimit-Reset` as Unix seconds. One download makes 8 such requests.
- Open-Meteo's free plan allows 600 calls a minute, 5,000 an hour, and 10,000 a day, for non-commercial use (https://open-meteo.com/en/pricing).

## Defects reproduced before the fix

- One simulated HTTP 503 stopped the download and left the new CSV beside the old manifest.
- The retry helper requested a 404 four times and cut `Retry-After: 60` to 5 seconds.
- A one-row CSV passed `build_warehouse(enforce_sla=True)` with status `WARN`.
- A build that failed its SLA gate still replaced Gold: PHP 255,681,599.40 became PHP 183,306,600.40.
- A second identical build doubled Bronze from 5 to 10 rows and findings from 4 to 8.
- After one of 5 rows was removed from the source, a kept database still had 5 projects and a new one had 4.
