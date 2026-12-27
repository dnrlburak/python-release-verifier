# Python Release Verifier

COM4541 AI-Assisted Software Engineering · Project 9 · Burak Dinarlı

The program checks whether a named feature was first introduced in a claimed Python 3 minor version. It uses a frozen, curated index of the official Python 3.10–3.13 release notes and their PEP references. A result includes a verdict, a passage summary, official links, and the retrieval trace.

![Retrieval Pipeline](docs/retrieval.svg)

## Evaluation summary (72 holdout claims)

| Mode | Label Acc | Grounded Acc | Macro-F1 | Citation Precision | False Decisive | p50 Latency |
|---|---:|---:|---:|---:|---:|---:|
| `primary_top1` | 40/72 | 38/72 | 0.5150 | 33/58 | 10 | 0.021 ms |
| `full_top1` | 63/72 | 63/72 | 0.8168 | 57/66 | 9 | 0.034 ms |
| `full_gated` | 70/72 | 70/72 | 0.9702 | 55/55 | 0 | 0.665 ms |
| `corrective` | 70/72 | 70/72 | 0.9702 | 55/55 | 0 | 0.934 ms |

*(Source: `results/evaluation.json` — 19 holdout feature families disjoint from the 8 development families.)*

## Start the demo

Use Python 3.11 or newer. Create a virtual environment if desired, then run:

```text
python -m pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 for the demo or http://127.0.0.1:8000/docs for the typed API. The classic standard-library demo is also available with `python app.py`. Clicking a citation opens the public documentation.

| Feature | Claim | Expected |
|---|---|---|
| tomllib | 3.12 | Refuted by the Python 3.11 release notes |
| type parameter syntax | 3.12 | Supported after secondary retrieval |
| stable JIT compiler | 3.13 | Insufficient evidence for a stable compiler |
| free threading extension behavior | 3.13 | Scope check abstains on a contextual change |

```text
python verifier.py --feature "tomllib" --version 3.12
python -m unittest -v
python evaluate.py --output-dir rerun
```

## Reproduce the training

The fitted coefficients and thresholds are already in `data/model.json`. To refit with the 24 development queries:

```text
python -m pip install -r requirements-train.txt
python train.py
python evaluate.py --output-dir rerun
```

The local evaluator is a logistic regression relevance model with six lexical match features. It is trained on 360 candidate pairs. The decision uses introduction metadata from an accepted record. The application uses a deterministic explanation template and frozen document snapshots. Core verification runs offline and independently of optional model review.

## Experiment design

- `data/corpus.psv` contains 27 introduction summaries and seven contextual records. Summaries paraphrase the official release notes. The version columns identify the corresponding official release. The `pepNNN` identifiers map to the PEP pages and the `contextNNN` items map to their release notes.
- `data/claims.psv` includes 24 development and 72 evaluation queries. The eight development feature families and 19 evaluation feature families are disjoint for answerable claims. Both sections were authored for this project. Blank evidence means the corpus and scope cannot establish a first-introduction claim.
- `results/evaluation.json` and `results/predictions.csv` contain label accuracy, evidence accuracy, macro-F1, citation precision counts, abstentions, individual errors and timings. `results/before_context_guard.json` preserves the first evaluation. The final numbers are a regression run on the same 72 cases after adding a generic context-only check.
- Same-corpus controls: both the full-index gate and corrective gate reach 70/72. The full index top result reaches 63/72. The final gates leave 15/15 insufficient cases unresolved and miss two answerable paraphrases. Search in stages is useful as a test of partial-index recovery. With a 34-record index it had no accuracy gain over the full-index gate.

## Documentation & verification evidence

- [SRS](docs/SRS.md) and [SDD](docs/SDD.md) record requirements, components, and the request sequence.
- [Traceability](docs/Traceability.md) and [SPACE](docs/SPACE.md) document requirement coverage and automated workflow proxies.
- [Security review](docs/Security_Review.md) maps the OWASP scope, AST audit, OPA policy, and output controls.
- [Review notes](REVIEW.md) summarize code, test, and mutation review findings.
- The core evaluation artifacts are in `results/`. Run `python measure_space.py` for automated performance, activity and latency proxies. These metrics describe the application workflow. Satisfaction, collaboration and human productivity require a separate study.

```text
python -m pip install -r requirements-dev.txt
python security_audit.py
opa test policy -v
python -m pytest --cov=api --cov=app --cov=contracts --cov=controls --cov=judge --cov=policy_gate --cov=security_audit --cov=verifier --cov-report=term-missing
python -m mutmut run
python -m mutmut results
```

For integration tests using an installed OPA, set `COM4541_TEST_OPA` to its executable path. Mutmut 3 uses process forking, so run it in Linux or WSL. The current mutation scope is verifier.py. The earlier controls and policy configuration is archived in results/review/controls_config.toml.

### Optional local LLM review

Install [OPA](https://www.openpolicyagent.org/docs/) and [llama.cpp](https://github.com/ggml-org/llama.cpp/releases), and download a compatible GGUF model. The recorded baseline is [SmolLM2-360M-Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-360M-Instruct-GGUF) with llama.cpp b12590. Start llama.cpp on loopback using the downloaded model path:

```text
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080 -c 1024
```

Set `COM4541_OPA` to the OPA executable and `COM4541_LLAMA_PORT=8080`, then start uvicorn as above. On PowerShell use `$env:COM4541_OPA = "C:/path/to/opa.exe"` and `$env:COM4541_LLAMA_PORT = "8080"`. On Linux use shell environment variables or `export`. Submit a corrective decision to POST `/api/review` in /docs. The Pydantic-validated opinion is separate from the canonical verdict. The endpoint requires OPA and a configured model.

```text
python evaluate_judge.py --port 8080 --model-label "SmolLM2-360M-Instruct Q4_K_M"
```

Review uses GBNF, two labeled examples, a short evidence-based reason and strict evidence matching. See the recorded result files for the test outcomes and limitations.
