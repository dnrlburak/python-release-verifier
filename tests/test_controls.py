from dataclasses import asdict
import unittest

from contracts import JudgeOpinion, VerifyResponse
from controls import check_opinion, check_verdict
from verifier import Verifier


class ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Verifier()
        cls.refuted = VerifyResponse.model_validate(asdict(cls.engine.verify("tomllib", "3.12")))
        cls.supported = VerifyResponse.model_validate(asdict(cls.engine.verify("tomllib", "3.11")))
        cls.abstention = VerifyResponse.model_validate(asdict(cls.engine.verify("stable JIT compiler", "3.13")))

    def check(self, result, version="3.12", records=None):
        check_verdict(result, self.engine.records if records is None else records, claimed_version=version)

    def test_trusted_evidence_and_correct_version_decisions(self):
        self.assertIsNone(self.check(self.refuted))
        self.assertIsNone(self.check(self.supported, "3.11"))
        self.assertIsNone(self.check(self.abstention))

    def test_decisive_verdict_requires_correct_label(self):
        with self.assertRaisesRegex(ValueError, r"^Verdict must agree with the claimed and recorded versions\.$"):
            self.check(self.supported)

    def test_each_abstention_evidence_field_must_be_empty(self):
        for field in ("evidence_id", "introduction_version", "source_url", "detail_url"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, r"^An abstention must leave all evidence fields empty\.$"):
                self.check(self.abstention.model_copy(update={field: "unexpected"}))

    def test_decisive_verdict_requires_a_known_introduction(self):
        for records in ({}, {"pep680": self.engine.records["context701"]}):
            with self.assertRaisesRegex(ValueError, r"^A decisive verdict requires an indexed introduction record\.$"):
                self.check(self.refuted, records=records)

    def test_check_each_evidence_field_against_bundle(self):
        for field in ("introduction_version", "source_url", "detail_url"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, r"^Verdict evidence must match the trusted record\.$"):
                self.check(self.refuted.model_copy(update={field: "unexpected"}))

    def test_advisory_scope_and_single_line(self):
        valid = JudgeOpinion(consistent=True, evidence_id="pep680", reason="The cited release is 3.11.")
        self.assertEqual(check_opinion(valid, "pep680"), valid)
        with self.assertRaisesRegex(ValueError, r"^The reviewer must cite the supplied record\.$"):
            check_opinion(valid, "pep634")
        for value in ("  ", "first\nsecond", "bad\x00"):
            with self.assertRaisesRegex(ValueError, r"^The reviewer must return a single plain\-text explanation\.$"):
                check_opinion(valid.model_copy(update={"reason": value}), "pep680")
