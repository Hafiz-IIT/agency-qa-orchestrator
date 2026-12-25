from __future__ import annotations

from agency_qa_orchestrator import QAOrchestrator


def traceability_matrix(qa: QAOrchestrator) -> list[dict]:
    rows: list[dict] = []
    for requirement_id, requirement in sorted(qa.requirements.items()):
        artifacts = sorted(
            artifact.artifact_id
            for artifact in qa.artifacts.values()
            if requirement_id in artifact.covers
        )
        criteria = {}
        for criterion in requirement.criteria:
            key = (requirement_id, criterion)
            evidence_id = qa.verification_evidence.get(key)
            evidence = qa.evidence_records.get(evidence_id) if evidence_id else None
            criteria[criterion] = {
                "passed": qa.verifications.get(key),
                "evidence_id": evidence_id,
                "evidence_reference": evidence.reference if evidence else None,
                "evidence_sha256": evidence.content_sha256 if evidence else None,
                "verifier_id": evidence.verifier_id if evidence else None,
                "evidence_integrity_valid": qa._evidence_is_valid(evidence_id),
            }
        rows.append({
            "requirement_id": requirement_id,
            "text": requirement.text,
            "artifacts": artifacts,
            "criteria": criteria,
            "covered": bool(artifacts),
            "verified": all(value["passed"] is True and value["evidence_integrity_valid"] for value in criteria.values()),
        })
    return rows


def release_manifest(qa: QAOrchestrator) -> dict:
    matrix = traceability_matrix(qa)
    return {
        "delivery_ready": qa.delivery_ready(),
        "requirements_total": len(matrix),
        "requirements_covered": sum(int(row["covered"]) for row in matrix),
        "requirements_verified": sum(int(row["verified"]) for row in matrix),
        "evidence_records": len(qa.evidence_records),
        "coverage_gaps": qa.coverage_gaps(),
        "verification_gaps": qa.failed_or_unverified(),
        "traceability": matrix,
    }
