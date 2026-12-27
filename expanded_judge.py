"""Evaluate all remaining introduction records with balanced proposed verdicts."""
import argparse, asyncio, json
from pathlib import Path
import evaluate_judge as ej

def fixtures():
    seen={x[2] for x in ej.FIXTURES}
    records=[r for r in ej.Verifier().records.values() if r.kind=='intro' and r.id not in seen]
    return [(r.title,r.version if i%2==0 else '3.'+str(int(r.version[2:])+1),r.id) for i,r in enumerate(records)]

def report(d):
    cases=d['cases']
    pairs=list(zip(cases[::2],cases[1::2]))
    return dict(model=d['model'],correct=d['correct'],total=d['total'],valid=d['valid'],
                both_correct=sum(a['correct'] and b['correct'] for a,b in pairs),
                pairs=len(pairs),consistent_predictions=sum(c.get('opinion',{}).get('consistent',False) for c in cases),
                true_positive=sum(c['expected_consistency'] and c['correct'] for c in cases),
                true_negative=sum(not c['expected_consistency'] and c['correct'] for c in cases))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=8080)
    p.add_argument('--label',required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    ej.FIXTURES=fixtures()
    d=asyncio.run(ej.evaluate(a.port,a.label))
    d['paired_summary']=report(d)
    a.output.write_text(json.dumps(d,indent=2))
    print(report(d))
