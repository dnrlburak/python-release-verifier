# Supplemental test run | 27 December 2026

AI-assisted tests added after the report. No production source edits. Earlier results remain historical.
From Code/ install requirements-dev.txt. Run:

    python -m pytest -q -rs --cov=api --cov=app --cov=contracts --cov=controls --cov=judge --cov=policy_gate --cov=security_audit --cov=verifier --cov-report=term-missing
    python -m mutmut run --max-children 4
    python -m mutmut results

Same environment before/after: 398 to 443 of 453 statements. Before: 32 passed. After: 47 passed. One real OPA integration test skipped in both. The process double checks argument construction, Boolean parsing, failures, cancellation and timeout cleanup, not the installed OPA binary. The verifier tie test sets a positive margin in memory; deployment margin remains zero.

Mutmut 3.10.0: controls.py 43/56 before, 55/56 after. The 12 additional detections enforce exact error messages, not new verdict logic. Survivor 14 changes the fallback lookup key for a missing ID from an empty string to XXXX. Neither key exists in the supplied index. Equivalence is not claimed for arbitrary mappings. policy_gate.py 63/63. Combined 118/119 (99.16%) only on these two modules. Raw meta exit codes 1 = detected, 0 = survived. For the baseline use the original config and original controls test in a separate copy without test_policy.py or test_boundaries.py.
