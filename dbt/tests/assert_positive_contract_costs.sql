SELECT
    global_id,
    abc_php,
    contract_cost_php
FROM {{ ref('fct_flood_projects') }}
WHERE abc_php <= 0
   OR contract_cost_php <= 0
