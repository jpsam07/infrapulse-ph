Each code task starts with a failing test that uses real fixture rows and no network.

## 1. Record the evidence and the decision

- [ ] 1.1 Save the source findings from design.md under `.knowledge/raw/`, with the queries that produced them
- [ ] 1.2 Write ADR-0020 on comparing ongoing contracts with their original due date, and correct the "no due dates" statement in `conductor/production-grade-prompt.md`
- [ ] 1.3 Commit a fixture of real rows that covers every status, quarantine rule, and flag, and includes contracts from the existing ledger fixture

## 2. Download the pinned source

- [ ] 2.1 Add the ODCS contract with the revision, SHA-256, reference date, fields, and allowed statuses, and verify it loads
- [ ] 2.2 Download the file with the existing retry and all-or-nothing code, reuse a file with the right hash, and verify each download scenario
- [ ] 2.3 Record the newest revision in the refresh record, and verify the run succeeds with or without an answer

## 3. Build the tables

- [ ] 3.1 Load flood-control rows into Bronze and Silver with the quarantine rules and flags, and verify each rule on the fixture
- [ ] 3.2 Add the due-date meaning check to the quality gate, and verify that a failure leaves both sources unchanged
- [ ] 3.3 Add dbt models for contract status and its summary with tests, and verify that every ledger total is identical with and without the new source

## 4. Show the view

- [ ] 4.1 Export the summary and the list, and verify the counts against Silver
- [ ] 4.2 Add the "Unfinished" view with its limits, filters, and lazy loading, and verify it with browser tests that read the published file
- [ ] 4.3 Check the wording, both themes, mobile, and the missing-file case, and verify WCAG 2.2 AA

## 5. Run it everywhere

- [ ] 5.1 Cache the file by its hash in the Pages workflow, and verify a run with and without the cache
- [ ] 5.2 Run the full pipeline on the pinned file, and verify the counts in design.md
- [ ] 5.3 Run `tool/check_stack.sh` with the fixture, and verify the new tables in the containers

## 6. Finish

- [ ] 6.1 Update ADR-0017's consequences, `PRODUCT.md`, the data guide, source mapping, data dictionary, findings, glossary, runbook, changelog, tracks, and wiki, including the 1,480 contracts missing from the ledger
- [ ] 6.2 Run `make verify`, strict spec validation, the browser tests, and `tool/check_stack.sh`, and verify all pass locally and in CI
