import json
import os
from types import SimpleNamespace

import httpx
from fastapi.testclient import TestClient
import pytest

from api import create_app
from judge import LocalJudge
from policy_gate import PolicyGate, PolicyUnavailable
from security_audit import ALLOWED_IMPORTS, ROOT, audit_source

CLAIM = {"feature": "tomllib", "version": "3.12"}


class Gate:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.events = []

    async def permits(self, data):
        self.events.append(data)
        if self.allowed is None:
            raise PolicyUnavailable()
        return self.allowed


def fake_model(opinion):
    def respond(req):
        payload = json.loads(req.content)
        assert req.url.host == "127.0.0.1" and req.url.path == "/completion"
        assert payload["grammar"].startswith("root")
        assert "Trusted rules" in payload["prompt"] and "pep680" in payload["prompt"]
        assert payload["temperature"] == 0.0 and payload["stream"] is False
        return httpx.Response(200, json={"content": json.dumps(opinion)})
    return LocalJudge(35782, httpx.MockTransport(respond))


def test_async_web_api_preserves_demo_and_primary_contract():
    with TestClient(create_app()) as client:
        for resource in ("/", "/app.js", "/style.css", "/openapi.json"):
            assert client.get(resource).status_code == 200
        result = client.post("/api/verify", json=CLAIM)
        assert result.status_code == 200
        assert result.json()["decision"] == "refuted" and result.json()["evidence_id"] == "pep680"
        assert client.post("/api/review", json=CLAIM).status_code == 503


@pytest.mark.parametrize("data", [{"feature": "???", "version": "3.12"}, {**CLAIM, "version": 3.12},
                                  {**CLAIM, "mode": "unknown"}, {**CLAIM, "extra": 1}])
def test_typed_input_rejects_invalid_payloads(data):
    with TestClient(create_app()) as client:
        assert client.post("/api/verify", json=data).status_code == 422


def test_content_type_and_body_limit():
    with TestClient(create_app()) as client:
        assert client.post("/api/verify", content="bad").status_code == 415
        result = client.post("/api/verify", content=b"x"*4097, headers={"Content-Type": "application/json"})
        assert result.status_code == 413
        assert client.post("/api/verify", content="{", headers={"Content-Type": "application/json"}).status_code == 422


@pytest.mark.parametrize(("state","code"), [(False, 403), (None,503)])
def test_policy_errors_fail_closed(state, code):
    with TestClient(create_app(gate=Gate(state))) as client:
        assert client.post("/api/verify", json=CLAIM).status_code == code


def test_integrity_failure_is_not_returned():
    class IncorrectVerifier:
        records = {}
        def verify(self, *_args):
            from verifier import Verifier
            return Verifier().verify("tomllib", "3.12")
    with TestClient(create_app(engine=IncorrectVerifier())) as client:
        assert client.post("/api/verify", json=CLAIM).status_code == 500


def test_advisory_is_separate_from_verdict_and_policy_receives_provenance():
    gate = Gate()
    model = fake_model({"consistent": False, "evidence_id": "pep680", "reason": "Advisory disagreement."})
    with TestClient(create_app(gate=gate, judge=model)) as client:
        result = client.post("/api/review", json=CLAIM)
        assert result.status_code == 200
        data = result.json()
        assert data["verdict"]["decision"] == "refuted"
        assert data["judge"]["consistent"] is False and data["status"] == "reviewed"
        assert gate.events[1]["evidence"] == {"origin":"bundled_release_notes","id":"pep680","decision":"refuted"}
        assert client.post("/api/review",json={**CLAIM,"mode":"full_top1"}).status_code == 403
        unknown = client.post("/api/review",json={"feature":"stable JIT compiler","version":"3.13"}).json()
        assert unknown["judge"] is None and unknown["status"] == "no_decisive_evidence"


@pytest.mark.parametrize("opinion", [
    {"consistent": True, "evidence_id": "pep634", "reason": "wrong source"},
    {"consistent": "yes", "evidence_id": "pep680", "reason": "wrong type"},
    {"consistent": True, "evidence_id": "pep680", "reason": ""},
])
def test_bad_model_response_is_not_exposed(opinion):
    with TestClient(create_app(gate=Gate(), judge=fake_model(opinion))) as client:
        assert client.post("/api/review", json=CLAIM).status_code == 502


@pytest.mark.parametrize("response", [
    httpx.Response(200,json={"unexpected":True}),
    httpx.Response(200,content=b"x"*65537),
    httpx.Response(302,headers={"Location":"https://example.com"}),
])
def test_bad_model_envelope_and_redirect(response):
    model = LocalJudge(35782,httpx.MockTransport(lambda _req: response))
    with TestClient(create_app(gate=Gate(),judge=model)) as client:
        assert client.post("/api/review",json=CLAIM).status_code == 502


def test_invalid_local_judge_port():
    with pytest.raises(ValueError):
        LocalJudge(65536)


def test_ast_boundaries():
    for file in ALLOWED_IMPORTS:
        assert audit_source((ROOT / file).read_text(encoding="utf-8"), filename=file) == []
    findings = audit_source("import unapproved\nvalue = eval('1')", filename="controls.py")
    assert len(findings) == 2


def test_policy_executable_required_when_configured():
    with TestClient(create_app(gate=PolicyGate("/nonexistent/opa"))) as client:
        assert client.post("/api/verify", json=CLAIM).status_code == 503


@pytest.mark.skipif(not os.environ.get("COM4541_TEST_OPA"), reason="Set COM4541_TEST_OPA to an OPA executable")
def test_real_opa_policy_and_typed_demo_together():
    gate = PolicyGate(os.environ["COM4541_TEST_OPA"])
    model = fake_model({"consistent": True, "evidence_id":"pep680", "reason":"The release note says 3.11."})
    with TestClient(create_app(gate=gate,judge=model)) as client:
        assert client.post("/api/verify", json=CLAIM).status_code == 200
        assert client.post("/api/review", json=CLAIM).status_code == 200
