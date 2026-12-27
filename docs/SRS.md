# Software Requirements Specification

**COM4541 Project 9 · Python Release Verifier · Burak Dinarlı**

## 1. Introduction

**Purpose.** Verify the first Python 3 minor release that introduced a named feature. The development team needs an auditable answer when a coding assistant gives compatibility advice.

**Scope.** English, single-feature claims about Python 3.x. The evidence collection covers official Python 3.10–3.13 release-note summaries and PEP links. Later changes, unknown features, and unsupported qualifiers require an abstention. No hosted service, production rollout, or live search is assumed.

**Definitions.** An introduction record establishes when a feature first appeared. A context record documents behavior without sufficient introduction evidence. An advisory opinion is a local model's appraisal of a deterministic verdict.

## 2. Overall description

The user enters a feature and version. The verifier ranks documents and checks source relevance. It compares the claimed and documented versions only after selecting an introduction record. A local web UI and an async HTTP API share the engine. A separate advisory endpoint can consult a local model under policy.

Assumptions: Python 3.11 or newer, bundled corpus, loopback access. The enhanced API uses the listed dependencies. Advisory review requires OPA and a compatible local llama.cpp server. The CLI and classic demo use only the standard library.

## 3. Requirements and verification

| ID | Requirement | Evidence |
|---|---|---|
| FR-01 | The API shall accept a feature of 1–160 characters and a valid Python 3 minor version in a JSON object of at most 4 KB. | `tests/test_api.py`: typed input, media type and body limit |
| FR-02 | The engine shall support the four documented retrieval modes. Corrective mode shall assess primary candidates and consult the secondary index when the first evidence is weak. | `test_project.py`: fallback; `results/evaluation.json` |
| FR-03 | A verified response shall contain exactly one verdict and expose official links only for a decisive introduction record. | `tests/test_controls.py`: trust and evidence field invariants |
| FR-04 | The verifier shall abstain on missing or context-only evidence and expose the retrieval trace. | `test_project.py`: context cases; `results/predictions.csv` |
| FR-05 | When configured, the API shall enforce the Rego action policy and fail closed if the configured policy is unavailable. | `policy/verifier_test.rego`; API policy tests |
| FR-06 | Advisory review shall require OPA and trusted decisive evidence. Validated model output shall cite the selected evidence ID and leave the core verdict intact. | API review, schema, and provenance tests |
| NFR-01 | The core shall run offline from a bundled, read-only evidence corpus and expose no model-directed actions. | CLI, AST checks, and source design |
| NFR-02 | The application shall use loopback by default, reject model redirects, and bound review responses to 64 KB and a client timeout. | `tests/test_api.py`: review limits and redirects |
| NFR-03 | Release verification shall be reproducible on a fixed 72-claim test set with evidence-family-separated development and evaluation cases. | `evaluate.py`; trace and metrics JSON/CSV |
| NFR-04 | Automated tests shall report line coverage over the declared production modules and mutation outcomes over the declared integrity-control module. | `results/coverage.json`; `results/mutation_stats.json` |

This specification follows an IEEE 830-style outline. It defines project-specific requirements and verification evidence.
