# Security review for the local prototype

The security controls apply to the local verifier and optional advisory-review path. The static audit checks imports and known execution sinks in seven explicitly listed production modules. The policy adapter makes one fixed OPA CLI invocation without a shell and sends structured input on stdin. OPA evaluates a default-deny Rego policy. The language model receives an advisory task and returns plain text inside a typed response. It cannot change the canonical verdict or call tools.

| OWASP LLM Top 10 (2025) category | Project assessment |
|---|---|
| LLM01 Prompt Injection | Keep rules separate from JSON input, pass only bounded claim and bundled evidence, and constrain output. Prompt wording is defense in depth. The advisory result has no decision authority. |
| LLM02 Sensitive Information Disclosure | Inputs are intended for public technical claims. Model endpoint is loopback, receives no keys, and has no application secrets in its data. Users should avoid providing private code or credentials. |
| LLM03 Supply Chain | Requirements list dependency ranges. The OPA and llama.cpp release artifacts were checked against published hashes before use. Production dependency/SBOM scanning is outside this prototype review. |
| LLM04 Data and Model Poisoning | Run on a bundled evidence snapshot and a configured model path. The corpus and model remain trusted local inputs. |
| LLM05 Improper Output Handling | Strict DTO, evidence ID match, response size limit, plain-text UI and canonical links. |
| LLM06 Excessive Agency | Default-deny policy and fixed local adapter. No model-directed commands, tool access, or public writes. |
| LLM07 System Prompt Leakage | The prompt contains examples and review rules. It contains no secrets or credentials. |
| LLM08 Vector and Embedding Weaknesses | BM25 uses a single bundled collection with no multi-tenant vector store. Relevance and provenance are evaluated separately. |
| LLM09 Misinformation | A trusted introduction record determines the canonical verdict. Advisory disagreements are visible but do not override it. |
| LLM10 Unbounded Consumption | Bound requests, output, completion tokens and policy/model wait times. A public deployment would require rate limiting and isolation. |

Source: [OWASP Top 10 for Large Language Model Applications](https://genai.owasp.org/llm-top-10/).

## Reproduce checks

Run `python security_audit.py`, `opa test policy -v`, and `python -m pytest`. Set `COM4541_TEST_OPA` to the actual OPA executable to include the FastAPI integration test. This is a scoped assessment rather than a certification or a third-party penetration test.
