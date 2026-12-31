package infrapulse.lakehouse.access_test

import rego.v1

import data.infrapulse.lakehouse.access

test_public_viewer_gold_read_allowed if {
    access.allow with input as {
        "role": "public_viewer",
        "action": "read",
        "layer": "gold",
    }
}

test_public_viewer_quarantine_write_denied if {
    not access.allow with input as {
        "role": "public_viewer",
        "action": "write",
        "layer": "quarantine",
    }
}

test_public_viewer_review_mutation_denied if {
    not access.allow with input as {
        "role": "public_viewer",
        "action": "resolve_review",
        "layer": "review_queue",
    }
}

test_public_viewer_masks_audit_columns if {
    masked := access.masked_columns with input as {"role": "public_viewer"}
    "reviewer_email" in masked
    "raw_payload_json" in masked
    "quarantine_reason_internal" in masked
}

test_auditor_quarantine_read_and_review_resolve_allowed if {
    access.allow with input as {
        "role": "auditor",
        "action": "read",
        "layer": "quarantine",
    }
    access.allow with input as {
        "role": "auditor",
        "action": "resolve_review",
        "layer": "review_queue",
    }
}

test_platform_admin_full_access if {
    access.allow with input as {
        "role": "platform_admin",
        "action": "write",
        "layer": "bronze",
    }
}

test_auditor_and_admin_see_unmasked_columns if {
    every role in {"auditor", "platform_admin"} {
        count(access.masked_columns) == 0 with input as {"role": role}
    }
}
