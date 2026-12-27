"""Evaluate a configured local judge on balanced, held-aside citation fixtures."""
import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path
from time import perf_counter

import httpx

from contracts import VerifyRequest, VerifyResponse
from judge import LocalJudge
from verifier import Verifier

FIXTURES = [
    ("typed dict required and not required", "3.11", "pep655"),
    ("type parameter syntax", "3.11", "pep695"),
    ("override decorator", "3.12", "pep698"),
    ("exception groups", "3.10", "pep654"),
]


async def evaluate(port, label):
    engine = Verifier()
    judge = LocalJudge(port)
    rows = []
    for name, version, record_id in FIXTURES:
        record = engine.records[record_id]
        claim = VerifyRequest(feature=name, version=version)
        actual = "supported" if version == record.version else "refuted"
        opposite = "refuted" if actual == "supported" else "supported"
        for decision in (actual, opposite):
            opinion_request = VerifyResponse(decision=decision, evidence_id=record.id,
                                             introduction_version=record.version, source_url=record.url,
                                             detail_url=record.detail_url, explanation=record.passage,
                                             route="judge_evaluation", trace=[])
            start = perf_counter()
            row = {"input": asdict(record), "feature": name,
                   "claimed_version": version, "proposed": decision, "expected_consistency": decision == actual}
            try:
                opinion = await judge.review(claim, opinion_request)
                row["opinion"] = opinion.model_dump()
                row["correct"] = opinion.consistent == row["expected_consistency"]
            except (ValueError, httpx.HTTPError) as exc:
                row["error"] = type(exc).__name__
                row["correct"] = False
            row["seconds"] = round(perf_counter() - start, 4)
            rows.append(row)
    return {"model": label, "valid": sum("opinion" in row for row in rows),
            "correct": sum(row["correct"] for row in rows), "total": len(rows), "cases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8080)
    parser.add_argument("--model-label",required=True)
    parser.add_argument("--output",type=Path,default=Path("results/judge_evaluation.json"))
    args = parser.parse_args()
    result = asyncio.run(evaluate(args.port, args.model_label))
    args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(f'{result["valid"]}/{result["total"]} valid and {result["correct"]}/{result["total"]} correct')


if __name__ == "__main__":
    main()
