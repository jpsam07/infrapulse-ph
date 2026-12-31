-- Verify cumulative contractor totals at infra_year = 2025 equal direct DECIMAL(18,2) grouped sums.

WITH direct_sums AS (
    SELECT
        contractor_clean,
        COUNT(*)::INTEGER AS expected_projects,
        CAST(SUM(contract_cost_php) AS DECIMAL(18, 2)) AS expected_cost_php
    FROM {{ ref('fct_flood_projects') }}
    WHERE infra_year BETWEEN 2018 AND 2025
    GROUP BY contractor_clean
),
cum_final AS (
    SELECT
        contractor_clean,
        cumulative_project_count,
        cumulative_contract_cost_php
    FROM {{ ref('cum_contractor_annual_awards') }}
    WHERE infra_year = 2025
)
SELECT
    COALESCE(d.contractor_clean, c.contractor_clean) AS contractor_clean,
    d.expected_projects,
    c.cumulative_project_count,
    d.expected_cost_php,
    c.cumulative_contract_cost_php
FROM direct_sums d
FULL OUTER JOIN cum_final c
  ON d.contractor_clean = c.contractor_clean
WHERE d.expected_projects IS DISTINCT FROM c.cumulative_project_count
   OR d.expected_cost_php IS DISTINCT FROM c.cumulative_contract_cost_php
