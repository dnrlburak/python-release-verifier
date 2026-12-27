"""AI-authored paraphrase probes. Known families; no model tuning."""
from verifier import Verifier, rows, MODES, gold_label
import json
from pathlib import Path
cases=[
("read a TOML configuration with Python's bundled parser","3.11","pep680"),
("append diagnostic notes to a raised exception","3.11","pep678"),
("mark a subclass implementation as overriding its inherited method","3.12","pep698"),
("declare which individual TypedDict entries may be omitted","3.11","pep655"),
("declare a function generic with bracketed type parameters","3.11","pep695"),
("specify that a return type follows the current subclass","3.12","pep673"),
("type an arbitrary pack of type variables","3.12","pep646"),
("annotate a callback parameter specification","3.11","pep612"),
("write TOML files with tomllib","3.11",""),
("implicit padding of shorter zip iterables","3.10",""),
("enable a stable JIT by default","3.13",""),
("native support for variable declarations in JSON","3.12","")]
v=Verifier()
prior={r['feature'].casefold() for r in rows('claims.psv')}
out=[]
for f,version,gold in cases:
    assert f.casefold() not in prior
    target=gold_label(dict(version=version,gold=gold),v.records)
    out.append(dict(feature=f,version=version,gold=gold,target=target,outputs={m:v.verify(f,version,m).decision for m in MODES}))
Path('results/review/probes.json').write_text(json.dumps(out,indent=2))
print({m:sum(x['target']==x['outputs'][m] for x in out) for m in MODES})
