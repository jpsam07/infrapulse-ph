-- Verify every business key in both SCD2 dimensions has exactly one active row
-- and zero invalid intervals (valid_to <= valid_from).

WITH project_current_counts AS (
    SELECT global_id, SUM(CASE WHEN is_current THEN 1 ELSE 0 END) AS current_cnt
    FROM {{ ref('dim_project_status_scd2') }}
    GROUP BY global_id
    HAVING SUM(CASE WHEN is_current THEN 1 ELSE 0 END) <> 1
),
contractor_current_counts AS (
    SELECT contractor_clean, SUM(CASE WHEN is_current THEN 1 ELSE 0 END) AS current_cnt
    FROM {{ ref('dim_contractor_scd2') }}
    GROUP BY contractor_clean
    HAVING SUM(CASE WHEN is_current THEN 1 ELSE 0 END) <> 1
),
bad_intervals AS (
    SELECT project_scd_key AS scd_key
    FROM {{ ref('dim_project_status_scd2') }}
    WHERE valid_to IS NOT NULL AND valid_to < valid_from
    UNION ALL
    SELECT contractor_scd_key AS scd_key
    FROM {{ ref('dim_contractor_scd2') }}
    WHERE valid_to IS NOT NULL AND valid_to < valid_from
)
SELECT 'project_current_cnt' AS violation, global_id AS entity_key FROM project_current_counts
UNION ALL
SELECT 'contractor_current_cnt' AS violation, contractor_clean AS entity_key FROM contractor_current_counts
UNION ALL
SELECT 'bad_interval' AS violation, scd_key AS entity_key FROM bad_intervals
