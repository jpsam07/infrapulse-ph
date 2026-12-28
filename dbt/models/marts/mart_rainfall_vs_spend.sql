WITH spend AS (
    SELECT
        region_key,
        infra_year,
        COUNT(*) AS project_count,
        ROUND(SUM(contract_cost_php), 2) AS total_contract_cost_php
    FROM {{ ref('fct_flood_projects') }}
    WHERE infra_year IS NOT NULL
    GROUP BY region_key, infra_year
),
rain AS (
    SELECT
        region_key,
        weather_year,
        ROUND(SUM(precipitation_mm), 1) AS annual_precipitation_mm,
        SUM(CASE WHEN is_heavy_rain_day THEN 1 ELSE 0 END) AS heavy_rain_days
    FROM {{ ref('stg_weather_daily') }}
    GROUP BY region_key, weather_year
)
SELECT
    s.region_key,
    s.infra_year,
    s.project_count,
    s.total_contract_cost_php,
    r.annual_precipitation_mm,
    r.heavy_rain_days
FROM spend s
JOIN rain r
  ON s.region_key = r.region_key
 AND s.infra_year = r.weather_year
ORDER BY s.infra_year DESC, s.total_contract_cost_php DESC
