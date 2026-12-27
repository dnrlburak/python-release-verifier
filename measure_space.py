"""Measure automated proxies for a repeatable claim-checking workflow."""
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from verifier import Verifier, gold_label, rows

ROOT = Path(__file__).resolve().parent
MODES = ("full_top1","full_gated","corrective")


def measure():
    engine = Verifier()
    cases = [r for r in rows("claims.psv") if r["split"] == "test"]
    measurements = {}
    for mode in MODES:
        samples = []
        for case in cases:
            result = engine.verify(case["feature"], case["version"],mode)
            durations = []
            for _ in range(10):
                start = perf_counter_ns()
                engine.verify(case["feature"],case["version"],mode)
                durations.append((perf_counter_ns() - start)/1e6)
            samples.append((result.decision == gold_label(case,engine.records),
                            (result.evidence_id or "") == case["gold"],len(result.trace),median(durations)))
        measurements[mode] = {
            "correct_verdict_and_evidence":sum(label and evidence for label,evidence,_,_ in samples),
            "cases":len(samples),
            "mean_trace_steps":round(sum(r[2] for r in samples)/len(samples),2),
            "p50_local_ms":round(median(r[3] for r in samples),3),
        }
    return {
        "unit":"One automated verification request after a warm-up, ten timed repetitions per case.",
        "scope":"Offline core only. Network, OPA, startup, browser, model and human work excluded.",
        "dimensions":{
            "performance":"Correct verdict plus expected evidence, or correct abstention.",
            "activity":"Recorded retrieval and review stages per request, not developer activity.",
            "efficiency_and_flow":"Median local verification latency, not developer flow.",
            "satisfaction_and_well_being":"Unmeasured; no participants.",
            "communication_and_collaboration":"Unmeasured; no participants.",
        },
        "measurements":measurements,
    }


if __name__ == "__main__":
    result = measure()
    (ROOT/"results"/"space_proxies.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))
