"""Compare four retrieval strategies using the same fixed holdout queries."""
import csv
import json
import math
import platform
import statistics
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter_ns

from verifier import MODES, Verifier, gold_label, rows

LABELS = ("supported", "refuted", "insufficient_evidence")


def f1(traces, label):
    true = sum(r["gold_label"] == label == r["label"] for r in traces)
    expected = sum(r["gold_label"] == label for r in traces)
    returned = sum(r["label"] == label for r in traces)
    return 2 * true / (expected + returned) if expected + returned else 0.0


def classify(engine, cases, mode):
    decisions = []
    for case in cases:
        started = perf_counter_ns()
        verdict = engine.verify(case["feature"], case["version"], mode)
        duration = (perf_counter_ns() - started) / 1e6
        gold = gold_label(case, engine.records)
        retrieved = {item for step in verdict.trace for item in step["retrieved"]}
        decisions.append({"mode":mode, "id":case["id"], "category":case["category"],
                          "feature":case["feature"], "claimed_version":case["version"],
                          "gold_label":gold, "label":verdict.decision,
                          "gold_evidence":case["gold"], "evidence_id":verdict.evidence_id or "",
                          "evidence_retrieved":bool(case["gold"] and case["gold"] in retrieved),
                          "route":verdict.route, "latency_ms":round(duration, 4)})
    return decisions


def summarize(traces):
    count = len(traces)
    decisive = [r for r in traces if r["evidence_id"]]
    unknown = [r for r in traces if not r["gold_evidence"]]
    answered = count - len(unknown)
    latencies = sorted(r["latency_ms"] for r in traces)
    return {
        "cases": count,
        "label_correct": sum(r["gold_label"] == r["label"] for r in traces),
        "grounded_correct": sum(r["gold_label"] == r["label"] and r["gold_evidence"] == r["evidence_id"] for r in traces),
        "macro_f1": round(statistics.mean(f1(traces, label) for label in LABELS), 4),
        "decisive": len(decisive),
        "correct_citations": sum(r["gold_evidence"] == r["evidence_id"] for r in decisive),
        "answerable":answered,
        "gold_retrieved":sum(r["evidence_retrieved"] for r in traces),
        "insufficient_gold":len(unknown),
        "false_decisive":sum(bool(r["evidence_id"]) for r in unknown),
        "fallback":sum(r["route"] == "corrective" for r in traces),
        "p50_ms":round(statistics.median(latencies), 3),
        "p95_ms":round(latencies[math.ceil(count*.95)-1], 3),
    }


def evaluate(out):
    engine = Verifier()
    train = [c for c in rows("claims.psv") if c["split"] == "train"]
    cases = [c for c in rows("claims.psv") if c["split"] == "test"]
    train_families = {c["gold"] for c in train if c["gold"]}
    test_families = {c["gold"] for c in cases if c["gold"]}
    if train_families & test_families:
        raise ValueError("Train and holdout evidence families overlap.")
    if len({c["id"] for c in [*train,*cases]}) != len(train) + len(cases):
        raise ValueError("Case IDs must be unique.")
    results = {}
    all_traces = []
    for mode in MODES:
        traces = classify(engine, cases, mode)
        all_traces.extend(traces)
        results[mode] = summarize(traces)

    out.mkdir(parents=True, exist_ok=True)
    manifest={"corpus_records":len(engine.records), "training_queries":len(train),
              "training_families":len(train_families), "holdout_families":len(test_families),
              "holdout_queries":len(cases), "python":platform.python_version(),
              "system":platform.platform(), "modes":results}
    (out/"evaluation.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    with (out/"predictions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_traces[0]))
        writer.writeheader()
        writer.writerows(all_traces)
    return manifest


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).resolve().parent / "results")
    print(json.dumps(evaluate(parser.parse_args().output_dir), indent=2))
