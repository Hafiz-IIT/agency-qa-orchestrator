import unittest

from agency_qa_orchestrator import Artifact, QAOrchestrator, Requirement
from traceability import release_manifest, traceability_matrix


class TraceabilityTests(unittest.TestCase):
    def test_matrix_links_requirement_to_hashed_evidence(self):
        qa = QAOrchestrator()
        qa.add_requirement(Requirement("R1", "API works", ("tested",)))
        qa.add_artifact(Artifact("A1", "api.py", {"R1"}))
        qa.register_evidence(
            "ci-run-1", reference="ci://run/1", content=b"PASS",
            verifier_id="ci", verified_at=100,
        )
        qa.verify("R1", "tested", True, evidence_ref="ci-run-1")
        row = traceability_matrix(qa)[0]
        self.assertEqual(row["artifacts"], ["A1"])
        self.assertTrue(row["verified"])
        self.assertEqual(row["criteria"]["tested"]["evidence_sha256"],
                         "2f9acb02faa121bb2a3621951f57b4c690655337edee2e5ac350be2b3be88ea8")

    def test_release_manifest_exposes_unverified_evidence_gaps(self):
        qa = QAOrchestrator()
        qa.add_requirement(Requirement("R1", "API works", ("tested",)))
        manifest = release_manifest(qa)
        self.assertFalse(manifest["delivery_ready"])
        self.assertEqual(manifest["coverage_gaps"], ["R1"])
        self.assertEqual(manifest["verification_gaps"], ["R1:tested"])


if __name__ == "__main__":
    unittest.main()
