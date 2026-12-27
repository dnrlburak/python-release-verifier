"""Keep accepted verdicts and advisory reviews tied to the chosen official record."""
from collections.abc import Mapping

from contracts import JudgeOpinion, VerifyResponse
from verifier import Record


def check_verdict(result: VerifyResponse, records: Mapping[str, Record], *, claimed_version: str) -> None:
    evidence = (result.evidence_id, result.introduction_version, result.source_url, result.detail_url)
    if result.decision == "insufficient_evidence":
        if any(value is not None for value in evidence):
            raise ValueError("An abstention must leave all evidence fields empty.")
        return

    record = records.get(result.evidence_id or "")
    if record is None or record.kind != "intro":
        raise ValueError("A decisive verdict requires an indexed introduction record.")
    if evidence != (record.id, record.version, record.url, record.detail_url):
        raise ValueError("Verdict evidence must match the trusted record.")
    expected = "supported" if claimed_version == record.version else "refuted"
    if result.decision != expected:
        raise ValueError("Verdict must agree with the claimed and recorded versions.")


def check_opinion(opinion: JudgeOpinion, evidence_id: str) -> JudgeOpinion:
    if opinion.evidence_id != evidence_id:
        raise ValueError("The reviewer must cite the supplied record.")
    if not opinion.reason.strip() or any(ord(char) < 32 for char in opinion.reason):
        raise ValueError("The reviewer must return a single plain-text explanation.")
    return opinion
