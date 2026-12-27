"""Typed inputs and outputs for verification and advisory review."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Version = Annotated[str, StringConstraints(pattern=r"^3\.(?:0|[1-9][0-9]?)$")]
EvidenceId = Annotated[str, StringConstraints(pattern=r"^pep[0-9]{1,5}$")]
Mode = Literal["primary_top1", "full_top1", "full_gated", "corrective"]
Decision = Literal["supported", "refuted", "insufficient_evidence"]


class StrictModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class VerifyRequest(StrictModel):
    feature: Annotated[str, StringConstraints(min_length=1, max_length=160, pattern=r"[A-Za-z0-9]")]
    version: Version
    mode: Mode = "corrective"


class TraceStep(StrictModel):
    stage: str
    retrieved: list[str]
    best: str | None
    relevance: float | None


class VerifyResponse(StrictModel):
    decision: Decision
    evidence_id: EvidenceId | None
    introduction_version: Version | None
    source_url: str | None
    detail_url: str | None
    explanation: str
    route: str
    trace: list[TraceStep]


class JudgeOpinion(StrictModel):
    consistent: bool
    evidence_id: EvidenceId
    reason: Annotated[str, StringConstraints(min_length=1, max_length=240)]


class ReviewResponse(StrictModel):
    verdict: VerifyResponse
    judge: JudgeOpinion | None
    status: Literal["reviewed", "no_decisive_evidence"]
