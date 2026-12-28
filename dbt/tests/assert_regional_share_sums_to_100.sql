WITH totals AS (
    SELECT SUM(national_spend_share_pct) AS total_share
    FROM {{ ref('mart_regional_summary') }}
)
SELECT total_share
FROM totals
WHERE total_share IS NOT NULL
  AND ABS(total_share - 100.0) > 0.1
