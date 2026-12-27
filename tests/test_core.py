import pytest
from verifier import Verifier, rows, MODES, gold_label, terms, words, trigrams
v=Verifier()
def test_four_modes():
    for mode in MODES:
        r=v.verify('tomllib','3.11',mode)
        assert (r.decision,r.evidence_id,r.introduction_version)==('supported','pep680','3.11')
        assert v.verify('tomllib','3.10',mode).decision=='refuted'
def test_secondary():
    r=v.verify('override decorator','3.12')
    assert r.decision=='supported' and r.evidence_id=='pep698'
    assert r.route=='corrective'
def test_invalid():
    for f,version in [('','3.11'),('x'*161,'3.11'),('!','3.11'),('abc','2.7'),('abc','3.111'),('a','3.01')]:
        with pytest.raises(ValueError):
            v.verify(f,version)
    with pytest.raises(ValueError):
        v.verify('a','3.11','not_a_mode')
def test_absent():
    r=v.verify('xyznonexistent','3.12')
    assert r.decision=='insufficient_evidence' and r.evidence_id is None
    assert [x['stage'] for x in r.trace][:3]==['primary','rewrite','secondary']
def test_labels():
    for version,gold,expected in [('3.11','pep680','supported'),('3.12','pep680','refuted'),('3.11','','insufficient_evidence')]:
        assert gold_label(dict(version=version,gold=gold),v.records)==expected

def test_index_and_record_contract():
    from verifier import Index, features, probability, load_records, stem
    import math
    engine=Verifier()
    records=load_records()
    assert len(records)==34 and engine.records=={r.id:r for r in records}
    for idx,subset in [(engine.primary,{'3.10','3.11'}),(engine.secondary,{'3.12','3.13'}),(engine.full,{'3.10','3.11','3.12','3.13'})]:
        assert [r for r,_ in idx.docs]==[r for r in records if r.version in subset]
    rec=engine.records['pep680']
    assert rec.detail_url=='https://peps.python.org/pep-0680/'
    assert rec.url=='https://docs.python.org/3.11/whatsnew/3.11.html'
    assert engine.records['context701'].detail_url==engine.records['context701'].url
    idx=Index([rec])
    assert idx.idf['tomllib']==pytest.approx(math.log(4/3))
    assert idx.avg==len(terms(' '.join([*rec.search_terms,rec.title,rec.passage])))
    freq=idx.docs[0][1]['tomllib']
    assert idx.rank('tomllib')[0][1]==pytest.approx(math.log(4/3)*2.2*freq/(freq+1.2))
    assert idx.rank('absentword')==[]
    assert features(rec.title,rec)==[1,1,1,1,1,0]
    assert features('automatic tomllib',rec)[-1]==1
    assert probability([2],{'weights':[1.5],'intercept':-1})==pytest.approx(1/(1+math.exp(-2)))
    assert words('A_B-c3!')==['a','b','c3']
    assert terms('The libraries tested sorting tools')==['library','test','sort','tool']
    assert trigrams('A b')=={' a ','a b',' b '}
    assert [stem(w) for w in ('cats','ties','sing','ties','yes','doing','thing','coded','words')]==['cats','ties','sing','ties','yes','doing','thing','coded','word']

def test_trace_and_scope():
    from verifier import Verifier
    engine=Verifier()
    r=engine.verify('tomllib','3.11')
    assert r.trace[0]['stage']=='primary' and r.trace[0]['best']=='pep680'
    assert r.trace[0]['retrieved'][0]=='pep680'
    assert r.trace[0]['relevance']>=0.88
    assert r.route=='primary' and r.explanation==engine.records['pep680'].passage
    for rec in engine.records.values():
        if rec.kind=='context':
            assert engine.verify(rec.title,rec.version).route=='scope_check'
    assert engine.verify('tomllib','3.11','full_gated').route=='full'
    assert engine.verify('the','3.11').decision=='insufficient_evidence'
    engine.params['margin']=0.05
    engine.assess=lambda *args:[(engine.records['pep680'],1),(engine.records['pep634'],0.99)]
    assert engine.verify('tomllib','3.11','full_gated').decision=='insufficient_evidence'

def test_main(monkeypatch,capsys):
    import verifier,sys,json
    monkeypatch.setattr(sys,'argv',['verifier','--feature','tomllib','--version','3.11'])
    verifier.main()
    assert json.loads(capsys.readouterr().out)['decision']=='supported'
    sys.argv[-1]='invalid'
    with pytest.raises(SystemExit) as e:
        verifier.main()
    assert e.value.code==2
