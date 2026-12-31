WITH ordered AS (
    SELECT
        global_id,
        contract_id,
        batch_id,
        ingestion_batch_ts,
        infra_year,
        region_key,
        province_reported,
        psgc_province_code,
        has_psgc_region_mismatch,
        contractor_clean,
        is_joint_venture,
        type_of_work,
        CAST(abc_php AS DECIMAL(18, 2)) AS abc_php,
        CAST(contract_cost_php AS DECIMAL(18, 2)) AS contract_cost_php,
        completion_date_actual,
        project_record_hash AS record_hash,
        LAG(project_record_hash) OVER (
            PARTITION BY global_id
            ORDER BY ingestion_batch_ts ASC, batch_id ASC
        ) AS prev_record_hash
    FROM {{ source('infrapulse_main', 'silver_project_snapshots') }}
),
changes_only AS (
    SELECT *
    FROM ordered
    WHERE prev_record_hash IS NULL
       OR record_hash <> prev_record_hash
),
versioned AS (
    SELECT
        global_id,
        contract_id,
        batch_id,
        infra_year,
        region_key,
        province_reported,
        psgc_province_code,
        has_psgc_region_mismatch,
        contractor_clean,
        is_joint_venture,
        type_of_work,
        abc_php,
        contract_cost_php,
        completion_date_actual,
        record_hash,
        ROW_NUMBER() OVER (
            PARTITION BY global_id
            ORDER BY ingestion_batch_ts ASC, batch_id ASC
        ) AS version_number,
        ingestion_batch_ts AS valid_from,
        LEAD(ingestion_batch_ts) OVER (
            PARTITION BY global_id
            ORDER BY ingestion_batch_ts ASC, batch_id ASC
        ) AS valid_to
    FROM changes_only
)
SELECT
    global_id || '::v' || CAST(version_number AS VARCHAR) AS project_scd_key,
    global_id,
    contract_id,
    batch_id,
    version_number,
    infra_year,
    region_key,
    province_reported,
    psgc_province_code,
    has_psgc_region_mismatch,
    contractor_clean,
    is_joint_venture,
    type_of_work,
    abc_php,
    contract_cost_php,
    completion_date_actual,
    record_hash,
    valid_from,
    valid_to,
    (valid_to IS NULL) AS is_current
FROM versioned
ORDER BY global_id, version_number
