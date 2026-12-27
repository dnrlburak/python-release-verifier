# Requirements and tests · Project 9

The identifiers correspond to SRS.md. Tests refer to the 27 December run in results/review/pytest.txt. Each row identifies specific evidence and the limits of that evidence.

| ID | Acceptance check | Implementation | Test or artifact |
|---|---|---|---|
| FR-01 | Invalid feature or version rejected, unsupported content type 415, oversized JSON 413 | api.py, contracts.py | tests/test_api.py · test_typed_input_rejects_invalid_payloads, test_content_type_and_body_limit |
| FR-02 | Four modes return supported/refuted for tomllib. Secondary search finds override | verifier.py | tests/test_core.py · test_four_modes, test_secondary |
| FR-03 | Evidence fields match one trusted introduction and its version | controls.py | tests/test_controls.py · test_check_each_evidence_field_against_bundle, test_decisive_verdict_requires_correct_label |
| FR-04 | Context aliases and absent evidence abstain. Unknown query records rewrite | verifier.py | tests/test_core.py · test_trace_and_scope, test_absent |
| FR-05 | Denied policy returns 403. Unavailable policy returns 503. Real Rego decisions tested | api.py, policy_gate.py, policy/verifier.rego | tests/test_api.py · test_policy_errors_fail_closed, test_real_opa_policy_and_typed_demo_together; results/review/opa.txt |
| FR-06 | Only cited, typed reviews are returned. The model cannot replace the verdict | api.py, judge.py, controls.py | tests/test_api.py · test_advisory_is_separate_from_verdict_and_policy_receives_provenance; results/review/live.json |
| NFR-01 | Offline index and static import restrictions | verifier.py, security_audit.py | tests/test_api.py · test_ast_boundaries; tests/test_boundaries.py · test_audit. Static checks alone cannot prove isolation |
| NFR-02 | Bound response size and reject redirects. Inspect loopback and timeout settings | judge.py | tests/test_api.py · test_bad_model_envelope_and_redirect; source review for timeout and host |
| NFR-03 | Disjoint train/test evidence and 288 replayed decisions | data/claims.psv, paired.py | test_project.py · test_holdout_families_are_disjoint; results/review/paired.json |
| NFR-04 | Report eight-module line coverage and distinguish mutation scopes | pyproject.toml | results/review/coverage.json, core_final.meta; results/test_upgrade/*.meta |
