WITH ranked AS (
    SELECT
        contractor_clean,
        is_joint_venture,
        COUNT(*) AS project_count,
        ROUND(SUM(contract_cost_php), 2) AS total_contract_cost_php
    FROM {{ ref('fct_flood_projects') }}
    GROUP BY contractor_clean, is_joint_venture
),
shares AS (
    SELECT
        contractor_clean,
        is_joint_venture,
        project_count,
        total_contract_cost_php,
        ROUND(
            100.0 * total_contract_cost_php / NULLIF(SUM(total_contract_cost_php) OVER (), 0),
            4
        ) AS spend_share_pct,
        ROUND(
            100.0 * SUM(total_contract_cost_php) OVER (ORDER BY total_contract_cost_php DESC)
            / NULLIF(SUM(total_contract_cost_php) OVER (), 0),
            2
        ) AS cumulative_spend_pct
    FROM ranked
)
SELECT
    contractor_clean,
    is_joint_venture,
    project_count,
    total_contract_cost_php,
    spend_share_pct,
    cumulative_spend_pct,
    ROUND(SUM(POWER(spend_share_pct, 2)) OVER (), 2) AS national_hhi
FROM shares
ORDER BY total_contract_cost_php DESC
