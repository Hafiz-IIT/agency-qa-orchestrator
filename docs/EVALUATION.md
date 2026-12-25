# Evaluation

## Question
Can explicit requirement-to-artifact traceability reduce false 'done' states in AI-assisted delivery workflows?

## Metrics
- Requirement coverage
- Verification coverage
- False-ready rate
- Unverified criterion count
- Reviewer reproducibility

## Falsification
- A missing requirement still yields ready=true.
- A failed criterion is ignored.
- An unknown criterion can be marked verified.


## Evidence integrity gate

A passing criterion now requires a registered evidence record containing non-empty bytes, a reference, verifier identity, timestamp, byte length and SHA-256 digest. The release gate recomputes the digest and blocks delivery if the in-memory evidence content no longer matches its registered digest. The traceability manifest exposes evidence IDs, references, hashes and verifier IDs. This prototype verifies the supplied evidence bytes; it does not independently establish that a CI system, reviewer identity or external evidence source is authentic. Durable signed evidence storage and authenticated reviewer identities remain deployment requirements.
