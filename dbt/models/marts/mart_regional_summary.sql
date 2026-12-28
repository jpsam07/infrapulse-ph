WITH regional AS (
    SELECT
        region_key,
        COUNT(*) AS project_count,
        ROUND(SUM(contract_cost_php), 2) AS total_contract_cost_php,
        ROUND(AVG(contract_cost_php), 2) AS avg_contract_cost_php,
        ROUND(AVG(budget_variance_pct), 4) AS avg_budget_variance_pct,
        ROUND(AVG(schedule_variance_days), 1) AS avg_schedule_variance_days,
        SUM(CASE WHEN has_psgc_region_mismatch THEN 1 ELSE 0 END) AS psgc_mismatch_count,
        SUM(CASE WHEN has_missing_municipality THEN 1 ELSE 0 END) AS missing_municipality_count,
        SUM(CASE WHEN is_cost_exceeds_abc THEN 1 ELSE 0 END) AS cost_exceeds_abc_count
    FROM {{ ref('fct_flood_projects') }}
    GROUP BY region_key
)
SELECT
    region_key,
    project_count,
    total_contract_cost_php,
    avg_contract_cost_php,
    avg_budget_variance_pct,
    avg_schedule_variance_days,
    psgc_mismatch_count,
    ROUND(100.0 * psgc_mismatch_count / NULLIF(project_count, 0), 2) AS psgc_mismatch_pct,
    missing_municipality_count,
    cost_exceeds_abc_count,
    ROUND(
        100.0 * total_contract_cost_php / NULLIF(SUM(total_contract_cost_php) OVER (), 0),
        2
    ) AS national_spend_share_pct,
    DENSE_RANK() OVER (ORDER BY total_contract_cost_php DESC) AS spend_rank
FROM regional
ORDER BY spend_rank
