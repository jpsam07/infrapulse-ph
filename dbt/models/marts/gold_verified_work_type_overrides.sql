WITH ranked_overrides AS (
    SELECT
        review_id,
        global_id,
        contract_id,
        predicted_class,
        resolved_class AS verified_work_type,
        reviewer_note,
        resolved_at,
        synced_at,
        ROW_NUMBER() OVER (
            PARTITION BY COALESCE(NULLIF(TRIM(global_id), ''), NULLIF(TRIM(contract_id), ''))
            ORDER BY resolved_at DESC NULLS LAST, synced_at DESC NULLS LAST, review_id DESC
        ) AS rn
    FROM {{ source('infrapulse_main', 'human_review_overrides') }}
    WHERE resolved_class IS NOT NULL
      AND TRIM(resolved_class) <> ''
      AND COALESCE(NULLIF(TRIM(global_id), ''), NULLIF(TRIM(contract_id), '')) IS NOT NULL
)
SELECT
    review_id,
    global_id,
    contract_id,
    predicted_class,
    verified_work_type,
    reviewer_note,
    resolved_at,
    synced_at
FROM ranked_overrides
WHERE rn = 1
