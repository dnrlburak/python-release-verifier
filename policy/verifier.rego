package verifier

import rego.v1

default allow := false

allow if {
    input.action == "verify"
    input.request.mode in {"primary_top1", "full_top1", "full_gated", "corrective"}
}

allow if {
    input.action == "review"
    input.request.mode == "corrective"
    input.evidence.origin == "bundled_release_notes"
    input.evidence.decision in {"supported", "refuted"}
    regex.match("^pep[0-9]{1,5}$", input.evidence.id)
}
