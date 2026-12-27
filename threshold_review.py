"""Post hoc sensitivity review. Does not modify stored parameters."""
import json
from pathlib import Path
from verifier import Verifier, rows, gold_label
def run():
    engine=Verifier()
    groups={'regression':[r for r in rows('claims.psv') if r['split']=='test'],
            'probes':json.loads(Path('results/review/probes.json').read_text())}
    output=[]
    for threshold in (.55,.40,.30,.15,.09):
        engine.params['threshold']=threshold
        for group,cases in groups.items():
            correct=grounded=false_decisive=0
            errors=[]
            for row in cases:
                gold=gold_label(row,engine.records)
                r=engine.verify(row['feature'],row['version'])
                ok=r.decision==gold
                same=(r.evidence_id or '')==row['gold']
                correct+=ok
                grounded+=ok and same
                false_decisive+=gold=='insufficient_evidence' and not ok
                if not (ok and same):
                    errors.append(dict(feature=row['feature'],expected=gold,target=row['gold'],decision=r.decision,record=r.evidence_id,trace=r.trace))
            output.append(dict(threshold=threshold,group=group,n=len(cases),correct=correct,grounded=grounded,false_decisive=false_decisive,errors=errors))
    return output
if __name__=='__main__':
    Path('results/review/thresholds.json').write_text(json.dumps(run(),indent=2))
