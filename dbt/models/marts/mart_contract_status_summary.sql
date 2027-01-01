SELECT
    status,
    region_key,
    MAX(reference_date) AS reference_date,
    COUNT(*) AS contract_count,
    SUM(contract_cost_php) AS contract_cost_php,
    COUNT(*) FILTER (contract_cost_php IS NULL) AS unknown_cost_count,
    COUNT(*) FILTER (is_past_original_due_date) AS past_original_due_date_count,
    COUNT(*) FILTER (is_past_due_and_unfinished) AS past_due_and_unfinished_count,
    SUM(contract_cost_php) FILTER (is_past_due_and_unfinished) AS past_due_and_unfinished_cost_php,
    COUNT(*) FILTER (is_past_original_due_date AND is_reported_complete) AS reported_complete_count
FROM {{ ref('fct_contract_status') }}
GROUP BY status, region_key
ORDER BY status, contract_count DESC
