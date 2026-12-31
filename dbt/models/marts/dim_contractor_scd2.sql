WITH contractor_batches AS (
    SELECT
        contractor_clean,
        batch_id,
        ingestion_batch_ts,
        BOOL_OR(is_joint_venture) AS is_joint_venture,
        COUNT(*) AS batch_project_count,
        COUNT(DISTINCT region_key) AS active_region_count,
        CAST(SUM(contract_cost_php) AS DECIMAL(18, 2)) AS batch_contract_cost_php,
        ARG_MAX(region_key, contract_cost_php) AS primary_region_key
    FROM {{ source('infrapulse_main', 'silver_project_snapshots') }}
    GROUP BY contractor_clean, batch_id, ingestion_batch_ts
),
hashed AS (
    SELECT
        contractor_clean,
        batch_id,
        ingestion_batch_ts,
        is_joint_venture,
        batch_project_count,
        active_region_count,
        batch_contract_cost_php,
        primary_region_key,
        MD5(
            COALESCE(CAST(is_joint_venture AS VARCHAR), '') || '|' ||
            COALESCE(primary_region_key, '') || '|' ||
            CAST(active_region_count AS VARCHAR)
        ) AS record_hash
    FROM contractor_batches
),
ordered AS (
    SELECT
        *,
        LAG(record_hash) OVER (
            PARTITION BY contractor_clean
            ORDER BY ingestion_batch_ts ASC, batch_id ASC
        ) AS prev_record_hash
    FROM hashed
),
changes_only AS (
    SELECT *
    FROM ordered
    WHERE prev_record_hash IS NULL
       OR record_hash <> prev_record_hash
),
versioned AS (
    SELECT
        contractor_clean,
        batch_id,
        is_joint_venture,
        primary_region_key,
        active_region_count,
        batch_project_count,
        batch_contract_cost_php,
        record_hash,
        ROW_NUMBER() OVER (
            PARTITION BY contractor_clean
            ORDER BY ingestion_batch_ts ASC, batch_id ASC
        ) AS version_number,
        ingestion_batch_ts AS valid_from,
        LEAD(ingestion_batch_ts) OVER (
            PARTITION BY contractor_clean
            ORDER BY ingestion_batch_ts ASC, batch_id ASC
        ) AS valid_to
    FROM changes_only
)
SELECT
    MD5(contractor_clean) || '::v' || CAST(version_number AS VARCHAR) AS contractor_scd_key,
    contractor_clean,
    batch_id,
    version_number,
    is_joint_venture,
    primary_region_key,
    active_region_count,
    batch_project_count,
    batch_contract_cost_php,
    record_hash,
    valid_from,
    valid_to,
    (valid_to IS NULL) AS is_current
FROM versioned
ORDER BY contractor_clean, version_number
