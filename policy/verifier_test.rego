package verifier

import rego.v1

test_verify_allows_documented_mode if {
    allow with input as {"action": "verify", "request": {"mode": "corrective"}}
}

test_default_rejects_unknown_action if {
    not allow with input as {"action": "run", "request": {"mode": "corrective"}}
}

test_review_requires_corrective_and_official_evidence if {
    allow with input as {"action": "review", "request": {"mode": "corrective"}, "evidence": {"origin": "bundled_release_notes", "decision": "refuted", "id": "pep680"}}
}

test_review_rejects_untrusted_evidence if {
    not allow with input as {"action": "review", "request": {"mode": "corrective"}, "evidence": {"origin": "user_input", "decision": "supported", "id": "pep680"}}
}

test_review_rejects_experimental_baseline if {
    not allow with input as {"action": "review", "request": {"mode": "full_top1"}, "evidence": {"origin": "bundled_release_notes", "decision": "supported", "id": "pep680"}}
}
