"""Exercise a real OPA process and a loopback model, independently of test doubles."""
import os,json
from fastapi.testclient import TestClient
from api import create_app
from policy_gate import PolicyGate
from judge import LocalJudge
from pathlib import Path
gate=PolicyGate(os.environ['COM4541_TEST_OPA'])
judge=LocalJudge(int(os.environ['COM4541_LLAMA_PORT']))
rows=[]
with TestClient(create_app(gate=gate,judge=judge)) as client:
    for version in ['3.11','3.12']:
        r=client.post('/api/review',json={'feature':'tomllib','version':version})
        rows.append({'version':version,'status':r.status_code,'response':r.json()})
Path('results/review/live.json').write_text(json.dumps(rows,indent=2))
assert all(r['status']==200 for r in rows)
