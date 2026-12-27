# Software Design Description

**COM4541 Project 9 · Python Release Verifier**

## Architecture and responsibilities

| Component | Module / interface | Responsibility |
|---|---|---|
| Presentation | `web/`, `api.py`, `app.py` | Input form, source links, retrieval trace, and loopback web entry point |
| Contracts | `contracts.py` | Strict Pydantic request, verdict, trace, and advisory models |
| Retrieval and domain logic | `verifier.py`, `data/` | BM25 candidates, trained relevance score, bounded query rewrite, and release comparison |
| Evidence checks | `controls.py` | Verify trusted source, version, decision consistency and advisory evidence |
| Policy | `policy_gate.py`, `policy/verifier.rego` | Default-deny action authorization when configured; a required gate for advisory review |
| Model adapter | `judge.py`, `prompts/judge.gbnf` | Few-shot, bounded local completion and grammar-constrained output |
| Evaluation | `evaluate.py`, `evaluate_judge.py`, `measure_space.py` | Core and advisory benchmarks and automated workflow measurements |

The verifier has no HTTP or model dependency. The API uses a thread pool for synchronous ranking and asynchronous I/O for policy and model requests. The app accepts injected engine, policy and review adapters for testing. Its model never receives a callable tool or user-selectable URL.

## Request sequence

```mermaid
sequenceDiagram
  participant U as Browser
  participant A as Async API
  participant P as OPA
  participant V as Verifier
  participant M as Local judge
  U->>A: Submit feature and version
  A->>A: Validate request DTO
  opt OPA configured
    A->>P: Authorize verify
    P-->>A: Boolean
  end
  A->>V: Rank, evaluate and compare
  V-->>A: Verdict and source trace
  A->>A: Check evidence integrity
  opt Advisory review with decisive evidence
    A->>P: Authorize review
    P-->>A: Boolean
    A->>M: Evidence and few-shot prompt
    M-->>A: Grammar-constrained opinion
    A->>A: Check result DTO and evidence ID
  end
  A-->>U: Verdict and optional opinion
```

## Decision and failure handling

An abstention carries no evidence ID, version or links. A decisive result must match the bundled introduction record in all four fields and agree with the claimed version. The provider receives only a bounded feature claim and the chosen record. Its opinion is separately labeled and cannot modify the verified verdict.

An invalid request returns 413, 415 or 422. A refused action returns 403. A configured policy failure returns 503. An invalid model response returns 502. The regular verification endpoint remains available independently of the advisory endpoint when the app is configured without policy or model integration. The classic launcher also remains available for offline evaluation.

## Data and traceability

The primary collection covers Python 3.10–3.11. The secondary collection covers 3.12–3.13. The retrieval trace records stage, candidates, selected record and relevance. See the SRS for requirement and test mapping. JSON and CSV evaluation evidence is under `results/`.

## Supplementary evidence

[Traceability matrix](Traceability.md) · [Corrective search](retrieval.svg) · [Advisory API](review.svg)
