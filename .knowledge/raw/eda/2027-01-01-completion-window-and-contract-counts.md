# Completion window and contract count receipt for ADR-0017 (2027-01-01)

Source: `data/raw/bettergov_flood_control.csv` (SHA-256 `92a448910212d3046b7b810f35c6ade3236710e9570da343ff2003eb299a6d8b`) and `silver_flood_projects`.

| Measure | Value |
|---|---|
| Rows | 9,855 |
| Distinct ContractIDs | 9,698 |
| Earliest and latest actual completion | 2022-07-01 and 2025-05-30 |
| Newest `EditDate` | 1754303523936 (2025-08-04 UTC) |
| Projects due before 2022-07-01 | 135 |
| Of those, more than 30 days late | 127 |
| Over 30 days late, all dated projects | 911 of 9,851 (9.25%) |
| Over 30 days late, due inside the window | 784 of 9,716 (8.07%) |
| Mean project cost, 2022 and 2023 | PHP 49.27M and PHP 58.63M |
| Median project cost, 2022 and 2023 | PHP 48.23M and PHP 49.00M |

Delay model check with the 135 projects removed (one-time run, baseline file not changed): 6,295 training rows, PR-AUC 0.1806 (0.1088 to 0.2976), baseline 0.0826, lift 0.0980 (0.0358 to 0.2081).

Region boundaries: geoBoundaries PHL ADM1 simplified, ID `PHL-ADM1-36201628`, CC BY 3.0 IGO, 17 regions.
