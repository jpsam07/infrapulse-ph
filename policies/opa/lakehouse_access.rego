package infrapulse.lakehouse.access

import rego.v1

# Default deny for all table and workflow actions
default allow := false

# Platform administrators have full access across all medallion layers and review workflows
allow if {
    input.role == "platform_admin"
}

# Public civic viewers may read Gold tables and public KPI views only
allow if {
    input.role == "public_viewer"
    input.action == "read"
    input.layer == "gold"
}

# Auditors may read Bronze, Silver, Gold, Quarantine, and review queue tables
allow if {
    input.role == "auditor"
    input.action == "read"
    input.layer in {"bronze", "silver", "gold", "quarantine", "review_queue"}
}

# Auditors may resolve human-in-the-loop review queue items
allow if {
    input.role == "auditor"
    input.action == "resolve_review"
    input.layer == "review_queue"
}

# Column-level masking rules for public civic viewers on Gold exports
masked_columns contains col if {
    input.role == "public_viewer"
    col in {"reviewer_email", "raw_payload_json", "quarantine_reason_internal"}
}

# Auditors and admins see unmasked internal audit metadata
masked_columns := set() if {
    input.role in {"auditor", "platform_admin"}
}
