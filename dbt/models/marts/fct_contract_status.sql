-- One row per flood-control contract in the DPWH status source. Never add its totals to the ledger's (ADR-0020).
SELECT
    *,
    (is_past_original_due_date AND NOT is_reported_complete) AS is_past_due_and_unfinished
FROM {{ ref('stg_contract_status') }}
