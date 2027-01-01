## Context

See proposal.md for motivation. All figures come from queries on 2027-01-01 of the three published revisions, and from a local build of the current ledger.

**The source**

| Revision | Uploaded | Contents |
|---|---|---|
| `dfea2ca3` | 2025-11-28 | 247,172 rows, 246,153 contracts |
| `417fc862` | 2026-01-14 | 248,220 contracts |
| `648ea96a` (newest) | 2026-01-22 | Same list file, plus `dpwh_transparency_data_all_details.parquet` with 248,421 contracts |

| Finding | Status | Evidence |
|---|---|---|
| Every ongoing contract has a due date | Verified | `expiryDate` is filled for 6,723 of 6,723. It exists only in the detailed file |
| That date is the original due date | Verified | For 9,571 of 9,585 single-project contracts shared with the ledger, it is exactly one day after `CompletionDateOriginal`. Of 893 shared contracts that finished more than 30 days late, 2 have a later expiry date, so extensions are not recorded |
| `category` is not a safe filter | Verified | Between the revisions, 1,802 contracts moved from the flood-control category to another label, often a budget code such as `GAA 2025 SSP`. `infraType` still says flood control for 1,767 of them |
| `infraType` finds the right contracts | Verified | It covers 9,697 of the ledger's 9,698 contracts. The other one is labeled `Roads` |
| The revisions hold no usable history | Verified | 33,868 contracts are in the flood-control category in both. None changed status or progress |
| Flood-control records are older than the upload | Inferred | The newest completion in that category is 2025-10-27, although the file was uploaded in January 2026 |
| `amountPaid` is unusable | Verified | It is 0 for every flood-control contract |
| `budget` is the contract cost | Verified | It matches the ledger's contract cost for 9,632 of 9,698 contracts |
| Some records contradict each other | Verified | 963 ongoing contracts past their due date report 100% progress. 3 contracts are completed in the ledger and ongoing here |
| The ledger is not complete inside its own window | Verified, cause unknown | 1,480 contracts completed from 2022-07-01 to 2025-05-30, worth PHP 113.00B, are only in the new source |

**Flood-control contracts by status (`infraType` is `Flood Control and Drainage`)**

| Status | Contracts | Contract cost |
|---|---|---|
| Completed | 27,941 | PHP 1,188.46B |
| On-Going | 6,723 | PHP 522.42B |
| For Procurement | 829 | Not awarded yet |
| Terminated | 136 | PHP 1.98B, missing for 65 |
| Not Yet Started | 118 | PHP 7.59B |

On 2025-10-27, 4,090 ongoing contracts were past their original due date. Of these, 3,127 reported less than 100% progress, worth PHP 224.24B.

**How the source was collected.** Its data card says the scraper used more than 70 browser fingerprints to vary its requests. The portal's API answers a plain request with HTTP 403. This project's rule is never to bypass access controls. It would use only the published CC0 file and never contact the portal, but the user should decide whether that is acceptable.

## Goals / Non-Goals

**Goals:** say how many flood-control contracts are unfinished and past due, with the limits of that claim on the same screen. Keep the ledger's numbers unchanged. Keep tests offline.

**Non-Goals:** a live status feed. The source has not changed since January 2026.

## Decisions

### Pin the revision, its hash, and its reference date together

The second ODCS contract holds the revision, the SHA-256 (`953f0bf9...`), and the reference date `2025-10-27`. Changing the source is then one reviewed pull request. The download uses the revision in the URL, so the file cannot change underneath the project.

The refresh asks the publisher for the newest revision. If it differs from the pin, the run record and the workflow log say so. The run does not fail, because nothing is broken.

- **Alternative, follow the newest revision:** loads new data without review. Field meanings and labels have already changed between revisions.

### Keep the file, and do not commit it

The file is 115 MB, so it goes to `data/raw/`, which Git ignores. If a file with the pinned hash is already there, no download happens. The Pages workflow caches it under that hash. An unchanged weekly run needs neither the file nor the cache, because the pinned hash is compared with the published one.

- **Alternative, read only the needed columns over HTTP:** smaller, but the SHA-256 of the whole file could not be checked.
- **Alternative, commit an extract:** works offline, but puts a hand-made copy of the data between the source and the site.

### Select by `infraType`

A contract belongs if its `infraType` is `Flood Control and Drainage`. By category alone, 1,306 ongoing contracts would be missing. Contracts that also list flood control next to roads or bridges are left out, and the docs say so.

### Compare with the original due date, as of a fixed date

An ongoing contract is **past its original due date** if `expiryDate` is earlier than the reference date. The site never calls it "late" or "delayed", because approved extensions and suspensions are not in the source.

The reference date is the newest completion in the frozen flood-control category. A later date would count contracts as unfinished after the source had stopped following them. Today's date would make the number grow each day without new data.

Contracts at 100% progress are counted apart, because the work may be done and only the paperwork open.

- **Alternative, publish no due-date comparison, as the plan said:** the plan's reason no longer holds. This would hide the most useful fact in the source.
- **What would change this decision:** evidence that `expiryDate` is revised when an extension is approved.

This is a public claim that is hard to take back, so it gets ADR-0020.

### Test what the due date means on every build

For contracts in both sources, the build counts how many have an expiry date one day after the ledger's original due date. The share is 99.9% today (9,680 of 9,694). Below 99%, the build stops and publishes nothing. This protects the claim if a new pin changes the field.

### Separate tables, one transaction

The new rows never enter `fact_flood_projects` or `obt_flood_control_serving`. New dbt models read the new Silver table. Both sources build in the same transaction, so a failure leaves the whole site as it was.

ContractID joins the two sources. It is used for the due-date test and to list contradictions, not to add up money.

### Quarantine broken rows, flag odd ones

Quarantined: a missing or repeated contract ID, an unknown status, progress outside 0 to 100, an ongoing contract without a cost or an expiry date, and a start or completion date that contradicts the others. In the pinned file this affects 2 completed contracts, `18PI0058` and `16DC0070`, whose dates contradict each other.

Kept and flagged: 100% progress but ongoing, completed in the ledger but ongoing here, and terminated without a cost.

### A sixth view, loaded when opened

The view needs about 7,800 rows, so its file loads only when a visitor opens it. It shows the counts by status, contracts past their due date by region, the three limits below, and a list with filters.

1. The records describe 2025-10-27, not today.
2. Extensions and suspensions are missing, so past due does not mean at fault.
3. These contracts are not part of the ledger's totals or its late rate.

- **Alternative, a section in Overview:** mixes two sources with different dates and populations on one screen.

## Risks / Trade-offs

- [Readers treat past due as proof of wrongdoing] → The limits sit beside the number, and the wording is tested.
- [Readers add the two sources together] → Each view names its source and date. No page shows a combined total.
- [The publisher deletes the dataset] → The build works while the cached file exists, and then fails with a clear error. The live site stays.
- [The portal stopped following flood-control contracts for a reason] → Unknown. The docs state the observation without guessing.
- [The 1,480 contracts missing from the ledger] → Recorded as an open question. This change does not alter the ledger.

## Migration Plan

Kept databases gain new tables on the next build. Nothing is converted. Merge into `dev`, then release. To roll back, revert the merge.

## Open Questions

- Why does the ledger lack 1,480 contracts that the new source lists as completed inside its window?
