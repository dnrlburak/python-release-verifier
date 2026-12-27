import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from app import handler
from verifier import Verifier, rows


class VerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Verifier()

    def test_cites_release_notes_for_refutation(self):
        v = self.engine.verify("tomllib", "3.12")
        self.assertEqual((v.decision, v.evidence_id, v.introduction_version), ("refuted", "pep680", "3.11"))
        self.assertTrue(v.source_url.startswith("https://docs.python.org/3.11/"))

    def test_fallback_finds_secondary_release(self):
        v = self.engine.verify("type parameter syntax", "3.12")
        self.assertEqual((v.decision, v.route), ("supported", "corrective"))
        self.assertIn("secondary", [step["stage"] for step in v.trace])

    def test_context_cannot_confirm_claim(self):
        v = self.engine.verify("stable JIT compiler", "3.13")
        self.assertEqual(v.decision, "insufficient_evidence")
        self.assertIsNone(v.source_url)

    def test_context_alias_cannot_resolve_related_introduction(self):
        for mode in ("corrective", "full_gated"):
            v = self.engine.verify("free threading extension behavior", "3.13", mode)
            self.assertEqual((v.decision, v.route), ("insufficient_evidence", "scope_check"))

    def test_invalid_version_is_rejected(self):
        for version in (None, "3.011", "3.12.0", "invalid"):
            with self.assertRaises(ValueError):
                self.engine.verify("tomllib", version)

    def test_holdout_families_are_disjoint(self):
        sets = {split: {c["gold"] for c in rows("claims.psv") if c["split"] == split and c["gold"]}
                for split in ("train","test")}
        self.assertTrue(sets["train"].isdisjoint(sets["test"]))


class HttpTests(unittest.TestCase):
    def test_demo_and_api(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), handler(Verifier())) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base = f"http://127.0.0.1:{server.server_port}"
            try:
                with urlopen(base, timeout=4) as response:
                    self.assertIn(b"Python Release Verifier", response.read())
                request = Request(base+"/api/verify", headers={"Content-Type":"application/json"},
                                  data=json.dumps({"feature":"tomllib","version":"3.11"}).encode())
                with urlopen(request, timeout=4) as response:
                    self.assertEqual(json.load(response)["decision"], "supported")
                request = Request(base+"/api/verify", headers={"Content-Type":"application/json"}, data=b"[]")
                with self.assertRaises(HTTPError) as error:
                    urlopen(request, timeout=4)
                self.assertEqual(error.exception.code, 400)
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
