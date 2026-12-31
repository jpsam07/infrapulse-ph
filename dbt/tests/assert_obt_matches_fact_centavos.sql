-- Singular dbt assertion: OBT serving mart must match fct_flood_projects row count and DECIMAL(18,2) totals exactly.
WITH fact_totals AS (
    SELECT
        COUNT(*) AS row_count,
        COALESCE(SUM(abc_php), CAST(0.00 AS DECIMAL(18, 2))) AS total_abc,
        COALESCE(SUM(contract_cost_php), CAST(0.00 AS DECIMAL(18, 2))) AS total_cost
    FROM {{ ref('fct_flood_projects') }}
),
obt_totals AS (
    SELECT
        COUNT(*) AS row_count,
        COALESCE(SUM(abc_php), CAST(0.00 AS DECIMAL(18, 2))) AS total_abc,
        COALESCE(SUM(contract_cost_php), CAST(0.00 AS DECIMAL(18, 2))) AS total_cost
    FROM {{ ref('obt_flood_control_serving') }}
)
SELECT
    f.row_count AS fact_rows,
    o.row_count AS obt_rows,
    f.total_abc AS fact_abc,
    o.total_abc AS obt_abc,
    f.total_cost AS fact_cost,
    o.total_cost AS obt_cost
FROM fact_totals f
CROSS JOIN obt_totals o
WHERE f.row_count <> o.row_count
   OR f.total_abc <> o.total_abc
   OR f.total_cost <> o.total_cost
