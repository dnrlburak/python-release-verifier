"""Paired regression analysis. Units: 19 evidence families and one conservative unknown group."""
import csv, random, json, math
from collections import defaultdict
from pathlib import Path
from verifier import MODES,Verifier
out=Path('results/review')
data=defaultdict(dict)
v=Verifier()
for r in csv.DictReader(open('results/predictions.csv')):
    got=v.verify(r['feature'],r['claimed_version'],r['mode'])
    assert (got.decision,got.evidence_id or '')==(r['label'],r['evidence_id'])
    data[r['id']][r['mode']]=r
assert len(data)==72 and all(len(row)==4 for row in data.values())
def correct(r):return int(r['gold_label']==r['label'])
def exact(b,c):
    n=b+c
    return min(1,2*sum(math.comb(n,i) for i in range(min(b,c)+1))/2**n)
def compare(m):
    rng=random.Random(4541)
    groups=defaultdict(list)
    for row in data.values():
        x,y=row['corrective'],row[m]
        assert x['gold_label']==y['gold_label'] and x['feature']==y['feature']
        groups[x['gold_evidence'] or 'unknown'].append(correct(x)-correct(y))
    values=[x for g in groups.values() for x in g]
    units=[(sum(g),len(g)) for g in groups.values()]
    draws=[]
    for _ in range(10000):
        a,b=zip(*rng.choices(units,k=len(units)))
        draws.append(100*sum(a)/sum(b))
    draws.sort()
    w,l=values.count(1),values.count(-1)
    return dict(baseline=m,win=w,loss=l,delta_pp=round(100*(w-l)/72,3),family_bootstrap95_pp=[round(draws[k],3) for k in (249,9749)],mcnemar_p=exact(w,l),cluster_sign_p=exact(sum(a>0 for a,b in units),sum(a<0 for a,b in units)))
rows=[compare(m) for m in MODES[:-1]]
for key in ['mcnemar_p','cluster_sign_p']:
    last=0
    for i,r in enumerate(sorted(rows,key=lambda x:x[key])):
        last=min(1,max(last,(3-i)*r[key]))
        r[key+'_holm']=last
(out/'paired.json').write_text(json.dumps(rows,indent=2))
print(rows)
