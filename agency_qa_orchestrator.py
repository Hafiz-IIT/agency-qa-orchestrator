from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import math


@dataclass(frozen=True)
class Requirement:
    requirement_id: str
    text: str
    criteria: tuple[str, ...]

    def __post_init__(self):
        if not isinstance(self.requirement_id, str) or not self.requirement_id.strip():
            raise ValueError("requirement_id must be non-empty")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("requirement text must be non-empty")
        if not isinstance(self.criteria, tuple) or not self.criteria or any(
            not isinstance(item, str) or not item.strip() for item in self.criteria
        ):
            raise ValueError("criteria must be a non-empty tuple of non-empty strings")
        if len(set(self.criteria)) != len(self.criteria):
            raise ValueError("criteria must be unique")


@dataclass(frozen=True)
class Artifact:
    artifact_id: str
    path: str
    covers: set[str] = field(default_factory=set)

    def __post_init__(self):
        if not isinstance(self.artifact_id, str) or not self.artifact_id.strip():
            raise ValueError("artifact_id must be non-empty")
        if not isinstance(self.path, str) or not self.path.strip():
            raise ValueError("artifact path must be non-empty")
        if not isinstance(self.covers, (set, frozenset)) or any(
            not isinstance(item, str) or not item.strip() for item in self.covers
        ):
            raise ValueError("covers must be a set of non-empty requirement IDs")
        object.__setattr__(self, "covers", frozenset(self.covers))


@dataclass(frozen=True)
class _EvidenceRecord:
    evidence_id: str
    reference: str
    content: bytes = field(repr=False)
    content_sha256: str
    byte_length: int
    verifier_id: str
    verified_at: float


class QAOrchestrator:
    def __init__(self):
        self.requirements: dict[str, Requirement] = {}
        self.artifacts: dict[str, Artifact] = {}
        self.evidence_records: dict[str, _EvidenceRecord] = {}
        self.verifications: dict[tuple[str, str], bool] = {}
        self.verification_evidence: dict[tuple[str, str], str] = {}

    def add_requirement(self, requirement: Requirement) -> None:
        if not isinstance(requirement, Requirement):
            raise TypeError("requirement must be a Requirement")
        if requirement.requirement_id in self.requirements:
            raise ValueError("requirement id already exists")
        self.requirements[requirement.requirement_id] = requirement

    def add_artifact(self, artifact: Artifact) -> None:
        if not isinstance(artifact, Artifact):
            raise TypeError("artifact must be an Artifact")
        if artifact.artifact_id in self.artifacts:
            raise ValueError("artifact id already exists")
        unknown = artifact.covers - set(self.requirements)
        if unknown:
            raise ValueError(f"artifact references unknown requirements: {sorted(unknown)}")
        self.artifacts[artifact.artifact_id] = artifact

    def register_evidence(
        self,
        evidence_id: str,
        *,
        reference: str,
        content: bytes,
        verifier_id: str,
        verified_at: float,
    ) -> str:
        for name, value in (("evidence_id", evidence_id), ("reference", reference), ("verifier_id", verifier_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        if evidence_id in self.evidence_records:
            raise ValueError("evidence id already exists")
        if not isinstance(content, bytes) or not content:
            raise ValueError("evidence content must be non-empty bytes")
        if isinstance(verified_at, bool) or not isinstance(verified_at, (int, float)) or not math.isfinite(verified_at):
            raise ValueError("verified_at must be a finite timestamp")
        digest = hashlib.sha256(content).hexdigest()
        self.evidence_records[evidence_id] = _EvidenceRecord(
            evidence_id=evidence_id,
            reference=reference.strip(),
            content=content,
            content_sha256=digest,
            byte_length=len(content),
            verifier_id=verifier_id.strip(),
            verified_at=float(verified_at),
        )
        return digest

    def _evidence_is_valid(self, evidence_id: str | None) -> bool:
        if not isinstance(evidence_id, str) or evidence_id not in self.evidence_records:
            return False
        record = self.evidence_records[evidence_id]
        return (
            len(record.content) == record.byte_length
            and hashlib.sha256(record.content).hexdigest() == record.content_sha256
        )

    def verify(
        self, requirement_id: str, criterion: str, passed: bool,
        *, evidence_ref: str | None = None,
    ) -> None:
        req = self.requirements[requirement_id]
        if criterion not in req.criteria:
            raise ValueError("criterion not registered")
        if not isinstance(passed, bool):
            raise ValueError("passed must be a boolean")
        key = (requirement_id, criterion)
        if passed and not self._evidence_is_valid(evidence_ref):
            raise ValueError("a passing verification requires registered, integrity-checked evidence")
        self.verifications[key] = passed
        if passed:
            self.verification_evidence[key] = evidence_ref
        else:
            self.verification_evidence.pop(key, None)

    def coverage_gaps(self) -> list[str]:
        covered = set().union(*(a.covers for a in self.artifacts.values())) if self.artifacts else set()
        return sorted(set(self.requirements) - covered)

    def failed_or_unverified(self) -> list[str]:
        issues: list[str] = []
        for req_id, req in sorted(self.requirements.items()):
            for criterion in req.criteria:
                key = (req_id, criterion)
                evidence_id = self.verification_evidence.get(key)
                if self.verifications.get(key) is not True or not self._evidence_is_valid(evidence_id):
                    issues.append(f"{req_id}:{criterion}")
        return issues

    def delivery_ready(self) -> bool:
        return bool(self.requirements) and not self.coverage_gaps() and not self.failed_or_unverified()

    def evidence_summary(self) -> dict:
        return {
            "requirements": len(self.requirements),
            "artifacts": len(self.artifacts),
            "evidence_records": len(self.evidence_records),
            "coverage_gaps": self.coverage_gaps(),
            "verification_gaps": self.failed_or_unverified(),
            "delivery_ready": self.delivery_ready(),
        }


if __name__ == "__main__":
    qa = QAOrchestrator()
    qa.add_requirement(Requirement("R1", "API returns health status", ("test passes",)))
    qa.add_artifact(Artifact("A1", "api.py", {"R1"}))
    evidence_id = qa.register_evidence(
        "health-test", reference="tests/test_api.py::test_health",
        content=b"PASS: health endpoint returns 200",
        verifier_id="local-ci", verified_at=1.0,
    )
    qa.verify("R1", "test passes", True, evidence_ref="health-test")
    print(qa.evidence_summary())
