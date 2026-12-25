import unittest
from dataclasses import replace

from agency_qa_orchestrator import Artifact, QAOrchestrator, Requirement


class QAOrchestratorTests(unittest.TestCase):
    def setUp(self):
        self.qa = QAOrchestrator()
        self.qa.add_requirement(Requirement("R1", "API returns health status", ("tested", "documented")))
        self.qa.add_artifact(Artifact("A1", "api.py", {"R1"}))

    def evidence(self, evidence_id, content=b"verified evidence"):
        self.qa.register_evidence(
            evidence_id, reference=f"evidence/{evidence_id}.txt", content=content,
            verifier_id="ci-reviewer", verified_at=100.0,
        )
        return evidence_id

    def test_uncovered_requirement_blocks_delivery(self):
        qa = QAOrchestrator()
        qa.add_requirement(Requirement("R1", "x", ("tested",)))
        self.assertFalse(qa.delivery_ready())
        self.assertEqual(qa.coverage_gaps(), ["R1"])

    def test_failed_criterion_blocks_delivery(self):
        self.qa.verify("R1", "tested", False)
        self.assertFalse(self.qa.delivery_ready())

    def test_verified_covered_delivery_passes_with_registered_evidence(self):
        self.qa.verify("R1", "tested", True, evidence_ref=self.evidence("test-run"))
        self.qa.verify("R1", "documented", True, evidence_ref=self.evidence("api-doc"))
        self.assertTrue(self.qa.delivery_ready())

    def test_passing_criterion_requires_registered_evidence(self):
        with self.assertRaisesRegex(ValueError, "registered"):
            self.qa.verify("R1", "tested", True, evidence_ref="tests/test_api.py::test_health")

    def test_evidence_is_content_hashed_and_tampering_blocks_delivery(self):
        evidence_id = self.evidence("test-run", b"CI PASS")
        self.qa.verify("R1", "tested", True, evidence_ref=evidence_id)
        record = self.qa.evidence_records[evidence_id]
        self.qa.evidence_records[evidence_id] = replace(record, content=b"CI FAIL")
        self.assertFalse(self.qa.delivery_ready())
        self.assertIn("R1:tested", self.qa.failed_or_unverified())

    def test_empty_or_invalid_evidence_is_rejected(self):
        with self.assertRaises(ValueError):
            self.qa.register_evidence("empty", reference="x", content=b"", verifier_id="reviewer", verified_at=1)
        with self.assertRaises(ValueError):
            self.qa.register_evidence("bad-time", reference="x", content=b"ok", verifier_id="reviewer", verified_at=float("nan"))

    def test_unknown_requirement_coverage_is_rejected(self):
        with self.assertRaises(ValueError):
            self.qa.add_artifact(Artifact("A2", "x.py", {"R2"}))

    def test_unknown_criterion_is_rejected(self):
        with self.assertRaises(ValueError):
            self.qa.verify("R1", "not-registered", True, evidence_ref="missing")

    def test_empty_requirements_are_not_release_ready(self):
        self.assertFalse(QAOrchestrator().delivery_ready())

    def test_artifact_coverage_is_immutable_and_defensively_copied(self):
        covered = {"R1"}
        artifact = Artifact("A2", "x.py", covered)
        covered.add("R2")
        self.assertEqual(artifact.covers, frozenset({"R1"}))
        with self.assertRaises(AttributeError):
            artifact.covers.add("R3")


if __name__ == "__main__":
    unittest.main()
