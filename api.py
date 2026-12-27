"""Async API and static demo for the deterministic verifier and optional review."""
import os
from dataclasses import asdict
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from pydantic import ValidationError

from contracts import ReviewResponse, VerifyRequest, VerifyResponse
from controls import check_verdict
from judge import LocalJudge
from policy_gate import PolicyGate, PolicyUnavailable
from verifier import Verifier

WEB = Path(__file__).resolve().parent / "web"
BODY_LIMIT = 4096
REQUEST_SCHEMA = {
    "requestBody": {"required": True, "content": {"application/json": {"schema": VerifyRequest.model_json_schema()}}}
}


async def read_claim(request: Request) -> VerifyRequest:
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json":
        raise HTTPException(415, "Use application/json.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > BODY_LIMIT:
            raise HTTPException(413, "Request exceeds 4 KB.")
        body.extend(chunk)
    try:
        return VerifyRequest.model_validate_json(body)
    except ValidationError as exc:
        raise HTTPException(422, "Provide a feature, a Python 3 minor version, and an optional supported mode.") from exc


def create_app(engine=None, gate=None, judge=None):
    verifier = Verifier() if engine is None else engine
    app = FastAPI(title="Python Release Verifier", version="2.0")

    @app.exception_handler(HTTPException)
    async def show_error(_request, exc):
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code)

    async def check_policy(action, claim, evidence=None):
        if gate is None:
            return
        data = {"action": action, "request": claim.model_dump()}
        if evidence is not None:
            data["evidence"] = {"origin": "bundled_release_notes", "id": evidence.evidence_id,
                                "decision": evidence.decision}
        try:
            allowed = await gate.permits(data)
        except (PolicyUnavailable, TimeoutError) as exc:
            raise HTTPException(503, "The configured policy could not authorize this operation.") from exc
        if not allowed:
            raise HTTPException(403, "The configured policy denied this operation.")

    async def resolve(claim):
        result = await run_in_threadpool(verifier.verify, claim.feature, claim.version, claim.mode)
        try:
            response = VerifyResponse.model_validate(asdict(result))
            check_verdict(response, verifier.records, claimed_version=claim.version)
        except ValueError as exc:
            raise HTTPException(500, "The evidence integrity check failed.") from exc
        return response

    @app.post("/api/verify", response_model=VerifyResponse, openapi_extra=REQUEST_SCHEMA)
    async def verify(request: Request):
        claim = await read_claim(request)
        await check_policy("verify", claim)
        return await resolve(claim)

    @app.post("/api/review", response_model=ReviewResponse, openapi_extra=REQUEST_SCHEMA)
    async def review(request: Request):
        if judge is None or gate is None:
            raise HTTPException(503, "Advisory review requires a configured local model and OPA policy.")
        claim = await read_claim(request)
        if claim.mode != "corrective":
            raise HTTPException(403, "Advisory review is available only in corrective mode.")
        await check_policy("verify", claim)
        result = await resolve(claim)
        if result.evidence_id is None:
            return ReviewResponse(verdict=result, judge=None, status="no_decisive_evidence")
        await check_policy("review", claim, result)
        try:
            opinion = await judge.review(claim, result)
        except (ValueError, httpx.HTTPError) as exc:
            raise HTTPException(502, "The local reviewer did not return a valid advisory opinion.") from exc
        return ReviewResponse(verdict=result, judge=opinion, status="reviewed")

    @app.get("/", include_in_schema=False)
    async def index():
        return FileResponse(WEB / "index.html")

    @app.get("/app.js", include_in_schema=False)
    async def frontend_script():
        return FileResponse(WEB / "app.js", media_type="text/javascript")

    @app.get("/style.css", include_in_schema=False)
    async def frontend_styles():
        return FileResponse(WEB / "style.css", media_type="text/css")

    return app


opa = os.environ.get("COM4541_OPA")
llama_port = os.environ.get("COM4541_LLAMA_PORT")
app = create_app(gate=PolicyGate(opa) if opa else None,
                 judge=LocalJudge(int(llama_port)) if llama_port else None)
