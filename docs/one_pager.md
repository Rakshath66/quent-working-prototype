Quentlex Freeze & Sign  One-Pager
====================================

In One Sentence
---------------
Generate a signed, verifiable compliance snapshot (JSON + PDF/A) that exchanges can trust without ever seeing the founders raw documents, with optional client-side encryption and a TEE-ready execution seam.

What You Deliver
----------------
- `snapshot.json`  deterministic outcomes (pass/fail/abstain), evidence labels, reviewer signature, attestation block, hashes.
- `snapshot.pdf` (PDF/A-1b)  one-page verifier summary with QR ? `/verify`.
- `/verify` API  public fingerprint, signer, status, engine_version, erb/results hashes.
- `bundle.zip`  structured artifact (`meta.json`, `results.json`, `erb.json`, README, PDF, snapshot JSON, optional `docs/` if export approved).

Privacy Posture
---------------
- Reviewer-only plaintext; exchanges only see artifacts + Verify.
- Optional client-side envelope encryption (AES-256-GCM + RSA-wrapped DEK). `meta.json` records encryption info so a future enclave can decrypt inside a TEE.
- Viewer sessions: TTL (30 min default), IP/device fingerprint pinning, watermark reviewer | IP | timestamp, JSONL page audit, single active session.
- Emergency export (admin-only) flips `plaintext_expanded=true`, audits the event, and copies founder docs to a quarantined store for bundle inclusion.

Verify & Anchor
---------------
- `json_sha256` computed over canonical snapshot; anchorable to Sepolia (dry-run in PoC without WEB3 envs).
- `scripts/verify.py` reproduces hash + signature; tampering yields `/verify` 422.

TEE Position
------------
- Today: software boundary (`attestation.tee.ok=false`, `image_hash=sha384:dummy`, vendor/policy placeholders).
- Tomorrow: enclave runner implements `AssessRunner.run`, decrypts bundle, proves image measurement via vendor attestation, KMS releases keys on allow-list match; artifacts unchanged.

AssessRunner Seam
-----------------
- `AssessRunner` Protocol (`run(bundle_path, erb_json) -> {results_hash,outcomes,flags}`) is the frozen contract.
- `LocalAssessRunner` drives the PoC; `future/tee/enclave_runner_stub.py` shows enclave drop-in.

Bundle Schema (export)
----------------------
```
meta.json      # jurisdiction, reg_version, engine_version, erb_hash, encryption, input hashes, file map
results.json   # engine_version, hashes, flags, outcomes
erb.json       # frozen obligations
snapshot.json  # signed canonical payload
snapshot.pdf   # PDF/A verifier summary
README.txt     # instructions for exchanges
[docs/]        # only if admin plaintext export authorised
```

Why Exchanges Care
------------------
- Deterministic, reviewer-signed artifact (no LLM trust me).
- Evidence-linked outcomes, visible QR verification, Sepolia timestamp.
- Minimal exposure: reviewer views originals through controlled viewer; bundles carry hashes/metadata, not raw text.
- Revocation switch + notifications keep downstream teams honest.