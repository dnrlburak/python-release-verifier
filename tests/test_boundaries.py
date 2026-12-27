import asyncio
import json
import runpy
import sys
from http.server import ThreadingHTTPServer
from threading import Thread
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import pytest
import app
from verifier import Verifier, gold_label
from judge import LocalJudge
import security_audit

def test_verdict_boundaries():
    v = Verifier()
    for feature in (None, "", "!", "x"*161):
        with pytest.raises(ValueError, match="feature"):
            v.verify(feature,"3.11")
    with pytest.raises(ValueError, match="mode"):
        v.verify("tomllib","3.11","unknown")
    for mode in ("primary_top1","full_top1","full_gated"):
        r=v.verify("tomllib","3.11",mode)
        assert r.decision == gold_label({"gold":"pep680","version":"3.11"},v.records)
    r=v.verify("xyznonexistent","3.12")
    assert r.decision=="insufficient_evidence"
    assert "rewrite" in [x["stage"] for x in r.trace]
    # Exercise the optional positive margin without changing deployed settings.
    v.params["margin"]=0.05
    rec=v.records["pep680"]
    with patch.object(v,"assess",return_value=[(rec,1.0),(v.records["pep634"],1.0)]):
        assert v.verify("tomllib","3.11","full_gated").decision=="insufficient_evidence"

def test_cli(monkeypatch,capsys):
    monkeypatch.setattr(sys,"argv",["verifier","--feature","tomllib","--version","3.11"])
    runpy.run_module("verifier",run_name="__main__")
    assert json.loads(capsys.readouterr().out)["decision"]=="supported"
    sys.argv[-1]="invalid"
    with pytest.raises(SystemExit) as e:
        runpy.run_module("verifier",run_name="__main__")
    assert e.value.code==2

def test_audit(monkeypatch,tmp_path,capsys):
    runpy.run_module("security_audit",run_name="__main__")
    assert "passed" in capsys.readouterr().out
    monkeypatch.setattr(security_audit,"ROOT",tmp_path)
    monkeypatch.setattr(security_audit,"ALLOWED_IMPORTS",{"demo.py":set()})
    (tmp_path/"demo.py").write_text("import math")
    with pytest.raises(SystemExit,match="math"):
        security_audit.main()

def test_no_review_without_evidence():
    with pytest.raises(ValueError,match="selected evidence"):
        asyncio.run(LocalJudge(8080).review(None,SimpleNamespace(evidence_id=None)))

def test_local_http():
    with ThreadingHTTPServer(("127.0.0.1",0),app.handler(Verifier())) as server:
        t=Thread(target=server.serve_forever,daemon=True)
        t.start()
        try:
            for path,data,kind,status in [
                ("/absent",None,"text/plain",404),("/absent",b"{}","application/json",404),
                ("/api/verify",b"{}","text/plain",415),("/api/verify",b"x"*4097,"application/json",400)]:
                req=Request(f"http://127.0.0.1:{server.server_port}"+path,data=data,headers={"Content-Type":kind})
                with pytest.raises(HTTPError) as e:
                    urlopen(req,timeout=3)
                assert e.value.code==status
                e.value.close()
        finally:
            server.shutdown()
            t.join()
