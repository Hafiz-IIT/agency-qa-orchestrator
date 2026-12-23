# Roadmap

## Original ambition

The intended system is an evidence-gated delivery and quality-assurance orchestrator for AI-assisted software work. Its purpose is to prevent an agent, contractor or delivery workflow from declaring completion solely on its own assertion. Requirements should remain traceable to concrete artifacts, acceptance criteria, independent verification evidence and a release decision.

## Target capabilities

1. Task and dependency graph linking requirements, implementation work, tests and deliverables.
2. Ingestion of CI/test/build/security-scan outputs as evidence records with source, run ID, commit SHA and artifact hashes.
3. Reviewer sign-off with explicit identity/authentication boundaries and separation of author from verifier.
4. Change-impact analysis mapping modified files to affected requirements and required regression tests.
5. Evidence freshness and provenance checks, including invalidation when artifacts, source commits or CI runs change.
6. Multi-agent handoff with explicit ownership, verification responsibilities and escalation.
7. Release manifests that explain not only readiness, but exactly which requirements remain uncovered, unverified or disputed.

## Engineering sequence

1. Add task dependencies.
2. Ingest test/CI results from reproducible sources.
3. Add authenticated reviewer sign-off and separation of duties.
4. Add change-impact and regression analysis.
5. Add evidence freshness, provenance and commit-bound attestations.
6. Evaluate false-ready and false-block outcomes on adversarial and incomplete-delivery scenarios.

## Current implementation boundary

The current prototype registers requirements, artifacts, hashes and caller-supplied verification records. It does not authenticate verifier identities, ingest live CI automatically, or provide a tamper-proof audit log. Those remain explicit future work.
