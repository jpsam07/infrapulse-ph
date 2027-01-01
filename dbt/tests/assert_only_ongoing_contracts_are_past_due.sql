SELECT *
FROM {{ ref('fct_contract_status') }}
WHERE is_past_original_due_date AND (status <> 'On-Going' OR expiry_date >= reference_date)
