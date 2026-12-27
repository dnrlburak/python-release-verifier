"""Fit the offline relevance evaluator using the designated development cases."""
import itertools
import json

from sklearn.linear_model import LogisticRegression

from verifier import DATA, FEATURE_NAMES, Verifier, features, gold_label, load_records, rows


def main():
    cases = [case for case in rows("claims.psv") if case["split"] == "train"]
    known = {case["gold"] for case in cases if case["gold"]}
    records = [record for record in load_records() if record.id in known or record.kind == "context"]
    pairs = [(features(case["feature"], record), int(case["gold"] == record.id))
             for case, record in itertools.product(cases, records)]
    estimator = LogisticRegression(class_weight="balanced", random_state=0, max_iter=1000)
    estimator.fit([x for x, _ in pairs], [y for _, y in pairs])
    params = {"type": "LogisticRegression", "feature_names": list(FEATURE_NAMES),
              "weights": estimator.coef_[0].tolist(), "intercept": float(estimator.intercept_[0]),
              "training_pairs": len(pairs), "training_queries": len(cases),
              "training_intro_records": len(known)}
    trials = []
    for threshold, margin in itertools.product((.55, .60, .65, .70, .75, .80), (.00, .06, .12, .18)):
        trial = {**params, "threshold":threshold, "high":max(threshold, .88), "low":.35, "margin":margin}
        engine = Verifier(trial, records)
        outcomes = [(gold_label(case, engine.records),
                     engine.verify(case["feature"], case["version"], "full_gated"), case["gold"]) for case in cases]
        errors = sum(v.evidence_id is not None and v.evidence_id != gold for _, v, gold in outcomes)
        correct = sum(v.decision == expected and (v.evidence_id or "") == gold
                      for expected, v, gold in outcomes)
        trials.append(((errors, -correct, threshold, margin), trial))
    selected = min(trials, key=lambda pair: pair[0])[1]
    (DATA / "model.json").write_text(json.dumps(selected, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(selected, indent=2))


if __name__ == "__main__":
    main()
