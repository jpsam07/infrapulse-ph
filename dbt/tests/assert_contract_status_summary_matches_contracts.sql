WITH summary AS (
    SELECT SUM(contract_count) AS contracts, SUM(contract_cost_php) AS cost, SUM(past_original_due_date_count) AS past_due
    FROM {{ ref('mart_contract_status_summary') }}
),
contracts AS (
    SELECT COUNT(*) AS contracts, SUM(contract_cost_php) AS cost, COUNT(*) FILTER (is_past_original_due_date) AS past_due
    FROM {{ source('infrapulse_main', 'silver_contract_status') }}
)
SELECT *
FROM summary
CROSS JOIN contracts
WHERE COALESCE(summary.contracts, 0) <> contracts.contracts
   OR COALESCE(summary.cost, 0) <> COALESCE(contracts.cost, 0)
   OR COALESCE(summary.past_due, 0) <> contracts.past_due
