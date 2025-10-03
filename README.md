Quentlex PoC - Freeze & Sign
====================================

Purpose
-------
- Deterministic compliance snapshot engine per PRD: deterministic rules, licensed reviewer overrides (<=3), signed `snapshot.json` + PDF/A one-pager, `/verify` and `/revoke`, with a TEE-ready AssessRunner seam.
- Optional client-side envelope encryption, secure reviewer-only viewer, verifiable artifacts (JSON/PDF/A), Sepolia anchoring stub, and revocation workflow.

Quick Start
-----------
- Install deps: `pip install -r requirements.txt` (or `docker build -t quentlex .`).
- Copy `.env.sample` to `.env`; set at minimum `DATA_DIR`, `QR_BASE_URL`, and Ed25519 keys. Optional: Web3 (Sepolia), Slack/Jira, KMS RSA keys.
- Launch API/UI: `uvicorn api.main:app --reload` and open `http://127.0.0.1:8000`.
- Helper scripts:
  * `scripts/make_dummy_pack.py` - generate sample founder pack.
  * `scripts/cse_encrypt.py` - AES-256-GCM + RSA-OAEP envelope encryption before upload.
  * `scripts/smoke.py` - automated upload -> assess -> viewer -> sign -> verify flow.
  * `scripts/go_no_go_checklist.py` - environment / signature / determinism gate.
  * `scripts/verify.py`, `scripts/anchor_decode.py` - signature & anchor inspection.

Immutable Contracts
-------------------
- `/upload` stores files by SHA-256. `/assess` executes frozen ERB once; duplicate packs return 409 with the same `snapshot_id`.
- `/verify` returns only `{ json_sha256, anchor_tx, status, reviewer{name,license_id,signed_at}, jurisdiction, reg_version, hashes{erb,results}, engine_version }`.
- `snapshot.json` includes deterministic `input_hashes`, `outcomes` (each non-abstain has >=1 evidence label), `flags`, `reviewer`, `revocation`, `attestation.tee{ok,image_hash,notes,attestation_report,vendor,policy}`, `anchor`, and internal `_bundle_meta`, `_erb_rules` for exports.
- Overrides: <=3 per snapshot (`override_limit_exceeded` on the 4th). Signature uses Ed25519 over canonical JSON bytes; tampering triggers `/verify` 422.
- Revocation: `/snapshots/{id}/revoke` (roles reviewer|platform_admin|exchange_operator) flips status, records reason, and drives Slack/Jira hooks if configured.

Security & Privacy
------------------
- Client-side encryption: `scripts/cse_encrypt.py` generates a per-pack DEK (AES-256-GCM), wraps it with RSA-OAEP (sample key). `bundle/meta.json` records `encryption.enabled`, `dek_encrypted`, `kms_key_id`, per-file IV/tag/path. Server keeps the flag for future enclave decryption.
- AssessRunner seam: `engine/assess_iface.AssessRunner` Protocol defines `run(bundle_path, erb_json) -> {results_hash,outcomes,flags}`. `LocalAssessRunner` drives the PoC; `future/tee/enclave_runner_stub.py` shows the drop-in enclave path.
- TEE attestation future: snapshot attestation block includes placeholder image hash, attestation report, vendor, and allowlist policy. A real enclave sets `tee.ok=true` only after vendor attestation + KMS allowlist approval.
- Secure viewer: TTL (default 30 min), IP/device fingerprint pinning (SHA-256 of reviewer/device/IP/UA), watermark "reviewer | IP | timestamp", single active session, audit JSONL per page. Admin-only `/snapshots/{id}/export_plaintext` copies originals to a quarantined folder, flips `plaintext_expanded=true`, and logs to `data/audit.log`.

Bundle Structure
----------------
`snapshots/{id}/bundle.zip` contains:
```
meta.json      # jurisdiction/reg_version/engine_version, erb_hash, encryption info, file map
results.json   # engine_version, hashes, flags, outcomes
erb.json       # frozen obligations
snapshot.json  # signed canonical snapshot
snapshot.pdf   # PDF/A-1b one-pager (QR -> /verify)
README.txt     # human instructions
[docs/]        # only present if plaintext export was approved
```
Artifacts never contain raw founder content unless `plaintext_expanded=true`. Verify consumers rely on QR/link; raw documents stay private.

Folders & Key Modules
---------------------
- `api/` - FastAPI endpoints (upload, assess, viewer, overrides, sign, verify, revoke, export, bundle).
- `engine/` - extraction (PyMuPDF/pdfminer/docx/xlsx), predicates, ERB hash, AssessRunner seam, anchor helper.
- `viewer/` - watermarking, session enforcement, fingerprinting, audit logs.
- `pdf/` - PDF/A-1b renderer (WeasyPrint preferred, ReportLab fallback) with metadata/ICC support.
- `scripts/` - smoke/golden/checklist/verify/anchor/CSE helpers.
- `future/tee/` - enclave runner stub illustrating the AssessRunner contract.

Operational Notes
-----------------
- Set `KMS_RSA_PUBLIC_KEY_PATH` / `KMS_RSA_PRIVATE_KEY_PATH` for the CSE demo (private key unused server-side today; enclave will consume it later).
- Attestation is honest: `tee.ok=false` until enclave attestation and KMS gating are wired.
- Configure `WEB3_*` to emit real Sepolia anchors; otherwise anchoring is marked dry-run.
- Viewer session logs live under `data/viewer_sessions/<session_id>/audit.jsonl`; admin export events append to `data/audit.log`.
