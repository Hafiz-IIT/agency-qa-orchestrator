import unittest

from claim_evidence import ClaimEvidence, require_current_claim_evidence, validate_claim_evidence


REPO = "Hafiz-IIT/agent-evidence-probes"
SHA = "a" * 40
HEX = "b" * 64


def record(**overrides):
    values = {
        "claim_id": "claim-001",
        "repository_full_name": REPO,
        "commit_sha": SHA,
        "workflow_run_url": f"https://github.com/{REPO}/actions/runs/123456",
        "artifact_name": "evaluation-results",
        "artifact_sha256": HEX,
        "result_sha256": "c" * 64,
        "conclusion": "success",
    }
    values.update(overrides)
    return ClaimEvidence(**values)


class ClaimEvidenceTests(unittest.TestCase):
    def test_valid_current_commit_evidence_is_accepted(self):
        result = require_current_claim_evidence(
            record(), expected_claim_id="claim-001",
            expected_repository=REPO, current_commit_sha=SHA,
        )
        self.assertTrue(result.valid)
        self.assertEqual(result.issues, ())

    def test_stale_commit_is_rejected(self):
        result = validate_claim_evidence(
            record(), expected_claim_id="claim-001",
            expected_repository=REPO, current_commit_sha="d" * 40,
        )
        self.assertFalse(result.valid)
        self.assertIn("stale_commit", result.issues)
        with self.assertRaisesRegex(ValueError, "stale_commit"):
            require_current_claim_evidence(
                record(), expected_claim_id="claim-001",
                expected_repository=REPO, current_commit_sha="d" * 40,
            )

    def test_wrong_repository_and_run_url_are_rejected(self):
        result = validate_claim_evidence(
            record(workflow_run_url="https://github.com/other/repo/actions/runs/123"),
            expected_claim_id="claim-001", expected_repository=REPO,
            current_commit_sha=SHA,
        )
        self.assertIn("workflow_run_url_mismatch", result.issues)

    def test_failed_workflow_and_bad_hashes_are_rejected(self):
        result = validate_claim_evidence(
            record(conclusion="failure", artifact_sha256="bad", result_sha256="bad"),
            expected_claim_id="claim-001", expected_repository=REPO,
            current_commit_sha=SHA,
        )
        self.assertIn("workflow_not_successful", result.issues)
        self.assertIn("invalid_artifact_sha256", result.issues)
        self.assertIn("invalid_result_sha256", result.issues)

    def test_claim_identity_and_sha_format_are_checked(self):
        result = validate_claim_evidence(
            record(commit_sha="short"),
            expected_claim_id="different-claim",
            expected_repository=REPO,
            current_commit_sha=SHA,
        )
        self.assertIn("claim_id_mismatch", result.issues)
        self.assertIn("invalid_commit_sha", result.issues)


if __name__ == "__main__":
    unittest.main()
