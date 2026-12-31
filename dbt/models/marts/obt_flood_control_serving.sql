WITH base AS (
    SELECT * FROM {{ ref('stg_flood_projects') }}
),
provinces AS (
    SELECT code, name, region_code
    FROM {{ source('infrapulse_main', 'bronze_psgc_provinces') }}
),
regions AS (
    SELECT code, name, island_group
    FROM {{ source('infrapulse_main', 'bronze_psgc_regions') }}
),
rain AS (
    SELECT
        region_key,
        infra_year,
        annual_precipitation_mm,
        heavy_rain_days
    FROM {{ ref('mart_rainfall_vs_spend') }}
),
overrides_by_gid AS (
    SELECT
        global_id,
        review_id,
        verified_work_type,
        reviewer_note,
        resolved_at
    FROM {{ ref('gold_verified_work_type_overrides') }}
    WHERE global_id IS NOT NULL AND TRIM(global_id) <> ''
),
overrides_by_cid AS (
    SELECT
        contract_id,
        review_id,
        verified_work_type,
        reviewer_note,
        resolved_at
    FROM {{ ref('gold_verified_work_type_overrides') }}
    WHERE (global_id IS NULL OR TRIM(global_id) = '')
      AND contract_id IS NOT NULL AND TRIM(contract_id) <> ''
)
SELECT
    b.global_id,
    b.batch_id,
    b.contract_id,
    b.project_id,
    b.infra_year,
    b.funding_year,
    b.region_reported,
    b.region_key,
    COALESCE(r.name, b.region_reported) AS region_official_name,
    COALESCE(r.island_group, 'UNKNOWN') AS island_group,
    b.province_reported,
    b.province_key,
    b.psgc_province_code,
    COALESCE(p.name, b.province_reported) AS province_official_name,
    COALESCE(b.psgc_province_code, 'UNMAPPED-' || b.province_key) AS location_key,
    b.psgc_expected_region_key,
    b.has_psgc_region_mismatch,
    b.municipality_clean,
    b.has_missing_municipality,
    b.project_description,
    b.type_of_work,
    COALESCE(og.verified_work_type, oc.verified_work_type) AS verified_work_type,
    COALESCE(og.verified_work_type, oc.verified_work_type, b.type_of_work) AS effective_work_type,
    (COALESCE(og.review_id, oc.review_id) IS NOT NULL) AS has_human_override,
    COALESCE(og.review_id, oc.review_id) AS override_review_id,
    COALESCE(og.resolved_at, oc.resolved_at) AS override_resolved_at,
    b.contractor_clean,
    b.is_joint_venture,
    CAST(b.abc_php AS DECIMAL(18, 2)) AS abc_php,
    CAST(b.contract_cost_php AS DECIMAL(18, 2)) AS contract_cost_php,
    b.budget_variance_pct,
    b.is_cost_exceeds_abc,
    b.start_date,
    b.completion_date_original,
    b.completion_date_actual,
    b.schedule_variance_days,
    (b.schedule_variance_days IS NOT NULL AND b.schedule_variance_days > 90) AS is_severely_delayed,
    b.latitude,
    b.longitude,
    rn.annual_precipitation_mm,
    rn.heavy_rain_days,
    b.event_time,
    b.ingestion_time,
    b.process_time,
    CURRENT_TIMESTAMP AS processing_time
FROM base b
LEFT JOIN provinces p ON b.psgc_province_code = p.code
LEFT JOIN regions r ON p.region_code = r.code
LEFT JOIN rain rn
  ON b.region_key = rn.region_key
 AND b.infra_year = rn.infra_year
LEFT JOIN overrides_by_gid og ON b.global_id = og.global_id
LEFT JOIN overrides_by_cid oc ON b.contract_id = oc.contract_id
