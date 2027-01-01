# Isolated stack check and volume backup receipt (2027-01-01)

> Source: local run in a temporary 6 GiB Colima VM, arm64
> Collected: 2027-01-01
> Published: 2027-01-01

A PostgreSQL container from the normal `infrapulse-ph` project, holding one test row, ran beside the check.

| Test | Result |
|---|---|
| `bash tool/check_stack.sh` | PASSED, exit 0, all nine services used |
| Docker volumes before and after | Identical |
| SHA-256 of every file in `data/` before and after | Identical |
| Test row after the check | Unchanged |
| Forced failure (`curl` replaced by a command that exits 7) | Exit 7, container logs printed, project removed |
| `make backup-volumes`, change the row, then the runbook restore | The original row came back |

Only the PostgreSQL volume was backed up and restored. The MLflow, Superset, and SeaweedFS volumes were not.
