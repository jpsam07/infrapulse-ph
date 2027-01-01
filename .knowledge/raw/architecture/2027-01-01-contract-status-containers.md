# Contract status in the containers receipt (2027-01-01)

> Source: `tool/check_stack.sh` and a pipeline run on the real files, in a temporary 6 GiB Colima VM, arm64
> Collected: 2027-01-01
> Published: 2027-01-01

- `tool/check_stack.sh` PASSED. After each of two pipeline runs, the export listed 10 unfinished contracts from the fixture, 4 of them past their original due date.
- On the real files, with a 2 GB limit, `medallion_pipeline_job` finished in 34 seconds and listed 7,806 contracts. Memory peaked at 641 MB, without the Dagster web page.
- All six steps succeeded, but the console showed success lines for only three. The log lines stop when `bi_exports` starts. A second run that read Dagster's own events showed all six. The cause was not investigated.

## Not run

CI, and the changed Pages workflow with its new cache.
