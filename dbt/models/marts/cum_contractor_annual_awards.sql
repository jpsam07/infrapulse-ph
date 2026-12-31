-- Sequential infra_year (2018 to 2025) cumulative dimensional table built via Y-1 FULL OUTER JOIN Y
-- Zero synthetic rows: driven strictly by real DPWH awards in fct_flood_projects.

{% set years = [2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025] %}

WITH annual_base AS (
    SELECT
        contractor_clean,
        infra_year,
        BOOL_OR(is_joint_venture) AS is_joint_venture,
        COUNT(*)::INTEGER AS annual_project_count,
        CAST(SUM(contract_cost_php) AS DECIMAL(18, 2)) AS annual_contract_cost_php
    FROM {{ ref('fct_flood_projects') }}
    WHERE infra_year BETWEEN 2018 AND 2025
    GROUP BY contractor_clean, infra_year
),
cum_2018 AS (
    SELECT
        contractor_clean,
        2018::INTEGER AS infra_year,
        is_joint_venture,
        annual_project_count,
        annual_contract_cost_php,
        annual_project_count AS cumulative_project_count,
        annual_contract_cost_php AS cumulative_contract_cost_php,
        [{'year': 2018, 'projects': annual_project_count, 'cost_php': annual_contract_cost_php}] AS annual_awards_history,
        1::INTEGER AS active_years_bitmask
    FROM annual_base
    WHERE infra_year = 2018
)
{% for yr in years[1:] %}
{% set prev_yr = yr - 1 %}
, cum_{{ yr }} AS (
    SELECT
        COALESCE(cur.contractor_clean, prev.contractor_clean) AS contractor_clean,
        {{ yr }}::INTEGER AS infra_year,
        COALESCE(cur.is_joint_venture, prev.is_joint_venture) AS is_joint_venture,
        COALESCE(cur.annual_project_count, 0)::INTEGER AS annual_project_count,
        CAST(COALESCE(cur.annual_contract_cost_php, 0.00) AS DECIMAL(18, 2)) AS annual_contract_cost_php,
        (COALESCE(prev.cumulative_project_count, 0) + COALESCE(cur.annual_project_count, 0))::INTEGER AS cumulative_project_count,
        CAST(
            COALESCE(prev.cumulative_contract_cost_php, CAST(0.00 AS DECIMAL(18, 2)))
            + COALESCE(cur.annual_contract_cost_php, CAST(0.00 AS DECIMAL(18, 2)))
            AS DECIMAL(18, 2)
        ) AS cumulative_contract_cost_php,
        CASE
            WHEN prev.annual_awards_history IS NULL THEN
                [{'year': {{ yr }}, 'projects': cur.annual_project_count, 'cost_php': cur.annual_contract_cost_php}]
            WHEN cur.annual_project_count IS NULL THEN
                prev.annual_awards_history
            ELSE
                LIST_CONCAT(
                    prev.annual_awards_history,
                    [{'year': {{ yr }}, 'projects': cur.annual_project_count, 'cost_php': cur.annual_contract_cost_php}]
                )
        END AS annual_awards_history,
        (
            (COALESCE(prev.active_years_bitmask, 0) << 1)
            | CASE WHEN COALESCE(cur.annual_project_count, 0) > 0 THEN 1 ELSE 0 END
        )::INTEGER AS active_years_bitmask
    FROM cum_{{ prev_yr }} prev
    FULL OUTER JOIN (
        SELECT * FROM annual_base WHERE infra_year = {{ yr }}
    ) cur
      ON prev.contractor_clean = cur.contractor_clean
)
{% endfor %}
, stacked AS (
    {% for yr in years %}
    SELECT * FROM cum_{{ yr }}
    {% if not loop.last %}UNION ALL{% endif %}
    {% endfor %}
)
SELECT
    contractor_clean,
    infra_year,
    is_joint_venture,
    annual_project_count,
    annual_contract_cost_php,
    cumulative_project_count,
    cumulative_contract_cost_php,
    annual_awards_history,
    active_years_bitmask,
    CAST(BIT_COUNT(active_years_bitmask) AS INTEGER) AS active_years_count
FROM stacked
ORDER BY contractor_clean, infra_year
