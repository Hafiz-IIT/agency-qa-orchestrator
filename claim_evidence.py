"""Cross-repository claim evidence metadata validation.

This module validates caller-supplied GitHub commit/run/artifact references.
It does not call GitHub, authenticate a publisher, or verify artifact bytes.
The caller must supply the current repository head SHA from a trusted source.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from urllib.parse import urlparse


_SHA40 = re.compile(r"^[0-9a-f]{40}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class ClaimEvidence:
    claim_id: str
    repository_full_name: str
    commit_sha: str
    workflow_run_url: str
    artifact_name: str
    artifact_sha256: str
    result_sha256: str
    conclusion: str


@dataclass(frozen=True)
class ClaimEvidenceVerification:
    valid: bool
    issues: tuple[str, ...]
    claim_id: str
    repository_full_name: str
    commit_sha: str
    workflow_run_url: str


def _nonempty(name: str, value: str) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_claim_evidence(
    evidence: ClaimEvidence,
    *,
    expected_claim_id: str,
    expected_repository: str,
    current_commit_sha: str,
) -> ClaimEvidenceVerification:
    if not isinstance(evidence, ClaimEvidence):
        raise TypeError("evidence must be a ClaimEvidence record")
    issues = []
    if not _nonempty("claim_id", evidence.claim_id) or evidence.claim_id != expected_claim_id:
        issues.append("claim_id_mismatch")
    if not _nonempty("repository_full_name", evidence.repository_full_name):
        issues.append("repository_missing")
    elif evidence.repository_full_name != expected_repository:
        issues.append("repository_mismatch")
    if not _SHA40.fullmatch(evidence.commit_sha or ""):
        issues.append("invalid_commit_sha")
    if not _SHA40.fullmatch(current_commit_sha or ""):
        issues.append("invalid_current_commit_sha")
    elif _SHA40.fullmatch(evidence.commit_sha or "") and evidence.commit_sha != current_commit_sha:
        issues.append("stale_commit")
    parsed = urlparse(evidence.workflow_run_url or "")
    path = [part for part in parsed.path.split("/") if part]
    if (
        parsed.scheme != "https"
        or parsed.netloc.lower() != "github.com"
        or len(path) != 5
        or path[2] != "actions"
        or path[3] != "runs"
        or not path[4].isdigit()
        or "/".join(path[:2]) != evidence.repository_full_name
    ):
        issues.append("workflow_run_url_mismatch")
    if not _nonempty("artifact_name", evidence.artifact_name):
        issues.append("artifact_name_missing")
    if not _SHA256.fullmatch(evidence.artifact_sha256 or ""):
        issues.append("invalid_artifact_sha256")
    if not _SHA256.fullmatch(evidence.result_sha256 or ""):
        issues.append("invalid_result_sha256")
    if evidence.conclusion != "success":
        issues.append("workflow_not_successful")
    return ClaimEvidenceVerification(
        valid=not issues,
        issues=tuple(issues),
        claim_id=evidence.claim_id,
        repository_full_name=evidence.repository_full_name,
        commit_sha=evidence.commit_sha,
        workflow_run_url=evidence.workflow_run_url,
    )


def require_current_claim_evidence(
    evidence: ClaimEvidence,
    *,
    expected_claim_id: str,
    expected_repository: str,
    current_commit_sha: str,
) -> ClaimEvidenceVerification:
    result = validate_claim_evidence(
        evidence,
        expected_claim_id=expected_claim_id,
        expected_repository=expected_repository,
        current_commit_sha=current_commit_sha,
    )
    if not result.valid:
        raise ValueError("claim evidence rejected: " + ", ".join(result.issues))
    return result
