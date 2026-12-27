# COM4541 · Project 9 | Experimental supplement
Burak Dinarlı · 27 December 2026

## What changed

This supplement extends the tests and evaluation without changing the production verifier, trained weights or original 72 claims. The AI assistant prepared the additional tests, analyses and documentation and executed the runs. The student supplied the seven self-ratings. Historical records remain under results/ and results/test_upgrade/. New raw evidence is in results/review/.

- [Ten requirements mapped to their tests](docs/Traceability.md)
- [Retrieval diagram](docs/retrieval.svg) and [review diagram](docs/review.svg), with editable Graphviz files
- [SPACE questionnaire and scope](docs/SPACE.md)

## Paired verdicts

All 288 verdicts and evidence IDs matched the frozen predictions on replay. Wins and losses are claims on which only one method was correct. Positive differences favor corrective retrieval.

| Comparator | Correct | Wins/losses | Difference, percentage points | 95% cluster bootstrap | Holm-adjusted exact McNemar p |
|---|---:|---:|---:|---:|---:|
| Primary top result | 40/72 | 31/1 | +41.67 | 18.33 to 59.72 | 4.61e-8 |
| Full top result | 63/72 | 9/2 | +9.72 | −6.67 to 27.08 | 0.1309 |
| Full gated | 70/72 | 0/0 | 0 | 0 to 0 | 1 |

The exact tests pair the same claims. Related claims may violate independence. We resampled 19 evidence families and one combined group for the 15 claims without gold evidence (10,000 draws, seed 4541). A sensitivity check using only the sign of each group's net wins gave Holm-adjusted p values of 0.0645, 1 and 1. The family-level result warrants caution even for the largest difference. The identical verdict accuracy patterns in the last comparison do not establish equivalence on new data.

## Stress probes

Twelve additional AI-authored phrases covered four supported, four refuted and four ungrounded claims. They reuse known sources and have no independent human labels. Scores in the same order as the table were 6, 8 and 7, with 7 for corrective. Four corrective errors were abstentions. A fifth incorrectly accepted “write TOML files with tomllib” because the cited record establishes parsing. The original qualifier list includes “writing” but misses “write”. Retain this example for regression testing and evaluate any future change on fresh examples.

## Advisory model

The original SmolLM2 reviewer always accepted and Qwen always rejected in eight recorded trials each. The extension tests only SmolLM2-360M-Instruct Q4_K_M, llama.cpp b12590. We excluded the original four fixtures, used the other 23 introduction records and supplied opposite proposals per claim. A pair is correct only when the reviewer accepts the correct proposal and rejects the other. This tests consistency given evidence, independent of retrieval. Records may overlap prompt examples. Temperature 0, seed 42, GBNF, 110 generated tokens maximum.

| Prompt | Valid | Correct | Correct rejections | Fully correct pairs |
|---|---:|---:|---:|---:|
| Original | 46/46 | 23/46 | 0/23 | 0/23 |
| Four-case contrast prompt | 46/46 | 24/46 | 1/23 | 1/23 |

The alternative also changed chat formatting, so its single additional success cannot be ascribed to the examples alone. Neither prompt provided reliable independent verification. The model remains advisory. The separate live API smoke check exercised actual OPA and llama.cpp for two tomllib requests. Both returned HTTP 200. This establishes connectivity only.

## Test evidence

OPA 1.23.3 passed five policy tests. With COM4541_TEST_OPA configured, all 56 pytest tests passed, including the real OPA integration test with a simulated model. Coverage was 443/453 executable statements across eight modules. The ten uncovered lines are in the classic app startup path.

| Mutmut 3.10.0 scope | Detected | Survived | No test |
|---|---:|---:|---:|
| Earlier controls + policy | 118/119 | 1 | 0 |
| Verifier, initial focused suite | 335/619 | 168 | 116 |
| Verifier, expanded focused suite | 507/619 | 112 | 0 |

The new scope uses tests/test_core.py. Mutmut temporarily changes the implementation and checks whether tests fail. Tests now exercise indexing, feature extraction, CLI behavior, thresholds and provenance. For example, changing the default mode to an invalid string fails a default-mode call. Surviving changes require individual review. They do not represent 112 confirmed defects. The 81.91% core score is distinct from the earlier two-module score.

## Reproduction from the Code directory

Install requirements-dev.txt, use Python 3.12 and Mutmut 3.10.0. Keep each mutation run in a fresh working copy. The supplied pyproject selects verifier.py. For the first pass replace tests/test_core.py with results/review/core_first.txt in a disposable copy.

    export COM4541_TEST_OPA=/absolute/path/to/opa
    "$COM4541_TEST_OPA" test policy -v
    python -m pytest -q --cov=api --cov=app --cov=contracts --cov=controls --cov=judge --cov=policy_gate --cov=security_audit --cov=verifier --cov-report=term-missing
    python -m mutmut run --max-children 4
    python paired.py
    python challenge.py

With the model named above (see README.md), start llama-server on 127.0.0.1 port 8080, context 2048, one slot, three CPU threads. Run the following from a second shell with the OPA variable exported. Binaries and weights are external dependencies.

    export COM4541_LLAMA_PORT=8080
    python expanded_judge.py --label SmolLM2-360M-Instruct-Q4_K_M --output results/review/smol46.json
    python contrast.py --label SmolLM2-360M-Instruct-Q4_K_M --output results/review/contrast46.json
    python live_check.py
