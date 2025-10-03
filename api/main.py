# main.py
import copy
import hashlib
import io
import json
import os
import tempfile
import uuid
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional
from zipfile import ZipFile

# Load environment variables from .env file
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi import Header, Request
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from .models import (
    AssessRequest,
    OverrideRequest,
    RevokeRequest,
    SignRequest,
    UploadResponse,
    VerifyResponse,
    ViewerStartRequest,
    ViewerStartResponse,
    ViewerPage,
)
from engine.erb import build_erb_hash, load_rules_for
from engine.hashutil import canonical_json_bytes, sha256_hex
from engine.crypto import load_ed25519_keys_from_env, sign_payload, verify_signature
from engine.anchor import anchor_snapshot
from pdf.pdfa import render_pdfa_onepager
from engine.assess_iface import LocalAssessRunner
from viewer.service import (
    start_session as start_viewer_session,
    get_page_image,
    ViewerSessionConflict,
    ViewerSessionForbidden,
    ViewerSessionExpired,
    ViewerSessionNotFound,
    ViewerPageNotFound,
)
from integrations.notify import notify_snapshot_signed, notify_snapshot_revoked


app = FastAPI(title="Quentlex PoC API")
app.mount("/ui", StaticFiles(directory="ui", html=True), name="ui")


@app.get("/", response_class=HTMLResponse)
def root():
    index_path = Path("ui/index.html")
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="ui_missing")
    return index_path.read_text(encoding="utf-8")


def get_data_dir() -> Path:
    p = Path(os.environ.get("DATA_DIR", "./data")).resolve()
    p.mkdir(parents=True, exist_ok=True)
    (p / "uploads").mkdir(parents=True, exist_ok=True)
    (p / "snapshots").mkdir(parents=True, exist_ok=True)
    (p / "pdf").mkdir(parents=True, exist_ok=True)
    return p


def parse_bearer_role(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        # Scaffold convention: token is a role name (e.g., "reviewer")
        return parts[1]
    return None


def load_snapshot(snapshot_id: str) -> dict:
    path = get_data_dir() / "snapshots" / f"{snapshot_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail="snapshot_not_found")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_snapshot(snapshot: dict) -> None:
    path = get_data_dir() / "snapshots" / f"{snapshot['snapshot_id']}.json"
    with path.open("w", encoding="utf-8") as f:
        # Deterministic, compact form on disk
        data = canonical_json_bytes(snapshot)
        f.write(data.decode("utf-8"))


def compute_pack_fingerprint(jurisdiction: str, reg_version: str, engine_version: str, input_hashes: List[dict], erb_hash: str) -> str:
    # Sort input hashes deterministically
    sorted_inputs = sorted(input_hashes, key=lambda x: (x.get("filename", ""), x.get("sha256", "")))
    payload = {
        "jurisdiction": jurisdiction,
        "reg_version": reg_version,
        "engine_version": engine_version,
        "input_hashes": sorted_inputs,
        "erb_hash": erb_hash,
    }
    return sha256_hex(canonical_json_bytes(payload)).hexdigest()


ATTESTATION_TEMPLATE = (
    "I, {name}, licensed {license_id}, reviewed the listed materials and attest that the outcomes reflect a "
    "professional opinion as of {timestamp}. This is not a guarantee. Evidence labels point to the specific "
    "sections reviewed. I understand this snapshot may be revoked if material facts change."
)


def normalize_and_validate_evidence(snapshot: dict) -> None:
    missing = []
    invalid = []
    for row in snapshot.get("outcomes", []):
        status = (row.get("status") or "").lower()
        evidence = row.get("evidence", [])
        if status not in {"abstain", "n/a"} and not evidence:
            missing.append(row.get("obligation_id"))
            continue

        normalized = []
        for label in evidence:
            if not isinstance(label, dict) or "ref" not in label or "ocr" not in label:
                invalid.append(row.get("obligation_id"))
                break
            ref = label["ref"]
            if not isinstance(ref, str) or ref.count(":") < 2:
                invalid.append(row.get("obligation_id"))
                break
            normalized.append({"ref": ref, "ocr": bool(label["ocr"])})
        else:
            if normalized:
                normalized.sort(key=lambda x: x["ref"])
                row["evidence"] = normalized
            continue
        # If loop did not continue, mark invalid
        continue

    if missing:
        raise HTTPException(status_code=400, detail={"error": "evidence_required", "obligations": missing})
    if invalid:
        raise HTTPException(status_code=400, detail={"error": "invalid_evidence_labels", "obligations": invalid})


def build_signature_payload(snapshot: dict) -> bytes:
    """Build the payload that gets signed/verified - With detailed logging"""
    import copy
    import json
    
    # Create a deep copy to avoid modifying the original
    snapshot_copy = copy.deepcopy(snapshot)
    
    # Log initial state
    print(f"BUILD_SIGNATURE_PAYLOAD: Initial keys: {list(snapshot_copy.keys())}")
    
    # Remove signature_proof if it exists
    # Remove signature_proof if it exists
    if "reviewer" in snapshot_copy and isinstance(snapshot_copy["reviewer"], dict):
        if "signature_proof" in snapshot_copy["reviewer"]:
            print("BUILD_SIGNATURE_PAYLOAD: Removing signature_proof from reviewer")
        reviewer = snapshot_copy["reviewer"]
        reviewer.pop("signature_proof", None)
        
        # FIXED: Ensure consistent field order in reviewer dict
        if reviewer:
            snapshot_copy["reviewer"] = {
                "name": reviewer.get("name"),
                "license_id": reviewer.get("license_id"), 
                "key_id": reviewer.get("key_id"),
                "reviewer_pubkey": reviewer.get("reviewer_pubkey"),
                "signed_at": reviewer.get("signed_at"),
                "attestation_text": reviewer.get("attestation_text")
            }
    # Remove ALL underscore-prefixed fields (runtime-only fields)
    keys_to_remove = [key for key in list(snapshot_copy.keys()) if key.startswith('_')]
    if keys_to_remove:
        print(f"BUILD_SIGNATURE_PAYLOAD: Removing runtime fields: {keys_to_remove}")
    for key in keys_to_remove:
        del snapshot_copy[key]
        print(f"BUILD_SIGNATURE_PAYLOAD: Removed {key}")
    
    # FIXED: Always normalize anchor to ONLY the signing-time fields
    if "anchor" in snapshot_copy:
        original_anchor = snapshot_copy["anchor"]
        print(f"BUILD_SIGNATURE_PAYLOAD: Original anchor: {original_anchor}")
        # Always use the exact same anchor structure for both signing and verification
        clean_anchor = {
            "chain": "sepolia",
            "tx": None
        }
        snapshot_copy["anchor"] = clean_anchor
        print(f"BUILD_SIGNATURE_PAYLOAD: Normalized anchor from {original_anchor} to {snapshot_copy['anchor']}")
    
    # FIXED: Always normalize revocation to signing-time state
    if "revocation" in snapshot_copy:
        original_revocation = snapshot_copy["revocation"]
        # Always use the exact same revocation structure for both signing and verification
        # IMPORTANT: Use the same field order as the original to ensure identical JSON
        snapshot_copy["revocation"] = {
            "reason": None,
            "revoked_by": None, 
            "status": "active",
            "ts": None
        }
        print(f"BUILD_SIGNATURE_PAYLOAD: Normalized revocation from {original_revocation} to {snapshot_copy['revocation']}")
    # Log final state
    print(f"BUILD_SIGNATURE_PAYLOAD: Final keys: {list(snapshot_copy.keys())}")
    
    # FIXED: Always normalize status to signing-time state
    if "status" in snapshot_copy:
        original_status = snapshot_copy["status"]
        # Always use "draft" status for signature payload consistency
        snapshot_copy["status"] = "draft"
        print(f"BUILD_SIGNATURE_PAYLOAD: Normalized status from {original_status} to {snapshot_copy['status']}")
    # Ensure deterministic JSON encoding
    # TEMPORARY DEBUG: Write the exact JSON to files for comparison
    import json
    debug_json = json.dumps(snapshot_copy, sort_keys=True, separators=(',', ':'))

    # Use timestamp to distinguish files
    import time
    timestamp = int(time.time() * 1000) % 10000  # last 4 digits of timestamp
    filename = f"payload_{timestamp}.json"
        
    with open(f"/tmp/{filename}", 'w') as f:
        f.write(debug_json)
        
    print(f"BUILD_SIGNATURE_PAYLOAD: Wrote debug to {filename}")

    # Ensure deterministic JSON encoding
    result = canonical_json_bytes(snapshot_copy)
    print(f"BUILD_SIGNATURE_PAYLOAD: Final payload size: {len(result)} bytes")

    # TEMPORARY DEBUG: Log the exact JSON structure before canonicalization
    # TEMPORARY DEBUG: Log the exact JSON structure before canonicalization
    import json

    # Debug the reviewer field specifically
    print(f"BUILD_SIGNATURE_PAYLOAD: Reviewer field: {snapshot_copy.get('reviewer', 'None')}")

    debug_json = json.dumps(snapshot_copy, sort_keys=True, separators=(',', ':'))
    print(f"BUILD_SIGNATURE_PAYLOAD: Debug JSON length: {len(debug_json)}")
    print(f"BUILD_SIGNATURE_PAYLOAD: Debug JSON hash: {hash(debug_json)}")
    # Log payload for debugging (first 200 chars)
    payload_str = result.decode('utf-8')
    print(f"BUILD_SIGNATURE_PAYLOAD: Payload preview: {payload_str[:200]}...")

    return result


def compute_verify_base(snapshot_id: str) -> str:
    base_url = os.environ.get("QR_BASE_URL", "https://verify.local/verify")
    return f"{base_url}?snapshot_id={snapshot_id}"


def bundle_readme(snapshot: dict, verify_url: str) -> str:
    lines = [
        "Quentlex Freeze & Sign Snapshot",
        "",
        f"Snapshot ID: {snapshot['snapshot_id']}",
        f"Jurisdiction: {snapshot.get('jurisdiction')} (reg {snapshot.get('reg_version')})",
        f"Reviewer: {snapshot.get('reviewer', {}).get('name')} ({snapshot.get('reviewer', {}).get('license_id')})",
        f"Signed At: {snapshot.get('reviewer', {}).get('signed_at')}",
        "",
        "Files:",
        "  - meta.json (jurisdiction/reg_version/engine_version, encryption metadata)",
        "  - results.json (hashes, flags, outcomes)",
        "  - erb.json (frozen obligations)",
        "  - snapshot.json (canonical, signed, deterministic)",
        "  - snapshot.pdf (PDF/A-1b, QR links to Verify)",
        "",
        "Verify Steps:",
        f"  1. Open {verify_url}",
        "  2. Confirm json_sha256 matches this bundle's snapshot.json",
        "  3. Check status (Active/Revoked) and anchor transaction",
        "",
        "Anchor Chain: Ethereum Sepolia (testnet)",
        "",
        "Note: Raw documents are only present if `plaintext_expanded=true` was approved (docs/).",
    ]
    return "\n".join(lines)


@app.post("/uploads", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    print(f"=== UPLOAD ENDPOINT CALLED ===")
    print(f"File name: {file.filename}")
    print(f"Content type: {file.content_type}")
    
    data_dir = get_data_dir()
    RAW_CHUNK = 1024 * 1024
    sha = sha256_hex()
    tmp_path = data_dir / "uploads" / f"tmp-{uuid.uuid4()}"
    with tmp_path.open("wb") as out:
        while True:
            chunk = await file.read(RAW_CHUNK)
            if not chunk:
                break
            sha.update(chunk)
            out.write(chunk)
    digest = sha.hexdigest()
    final_path = data_dir / "uploads" / digest
    if not final_path.exists():
        tmp_path.replace(final_path)
    else:
        tmp_path.unlink(missing_ok=True)
        
    print(f"File saved with SHA256: {digest}")
    return UploadResponse(file_id=str(uuid.uuid4()), sha256=digest)


@app.post("/assess")
def assess(req: AssessRequest):
    print("=== ASSESS ENDPOINT CALLED ===")
    print(f"Jurisdiction: {req.jurisdiction}")
    print(f"Reg version: {req.reg_version}")
    print(f"Engine version: {req.engine_version}")
    print(f"Input hashes count: {len(req.input_hashes)}")
    
    # Load rules for jurisdiction and compute erb_hash
    rules = load_rules_for(req.jurisdiction)
    engine_version = req.engine_version or "assess-1.0.0"
    erb_hash = build_erb_hash(rules, engine_version=engine_version)

    files = [ih.model_dump() if hasattr(ih, "model_dump") else ih.dict() for ih in req.input_hashes]

    data_dir = get_data_dir()
    tmp_dir = data_dir / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    bundle_meta = {
        "input_hashes": files,
        "encryption": {"enabled": False},
    }
    with tempfile.NamedTemporaryFile("w", delete=False, dir=tmp_dir, suffix=".json") as fh:
        fh.write(json.dumps(bundle_meta, sort_keys=True))
        bundle_path = fh.name

    runner = LocalAssessRunner(data_dir)
    try:
        assess_result = runner.run(bundle_path, rules)
    finally:
        try:
            os.unlink(bundle_path)
        except OSError:
            pass

    outcomes = assess_result["outcomes"]
    results_hash = assess_result["results_hash"]
    derived_flags = assess_result.get("flags", {})

    now = datetime.now(timezone.utc)
    # Deterministic snapshot_id derived from pack+rules+engine
    input_hashes_list = [ih.model_dump() if hasattr(ih, "model_dump") else ih.dict() for ih in req.input_hashes]
    pack_fp = compute_pack_fingerprint(req.jurisdiction, req.reg_version, engine_version, input_hashes_list, erb_hash)
    snapshot_id = f"qlx-{pack_fp[:16]}"

    # Enforce 409 on re-assess of same pack
    snap_path = get_data_dir() / "snapshots" / f"{snapshot_id}.json"
    if snap_path.exists():
        print(f"Snapshot already exists: {snapshot_id}")
        return JSONResponse(status_code=409, content={"detail": "snapshot_exists", "snapshot_id": snapshot_id})

    base_flags = {"stablecoin": False, "custody": False, "shariah": False, "sanctions": False}
    combined_flags = {**base_flags, **(req.flags or {}), **(derived_flags or {})}
    attestation_block = {
        "tee": {
            "ok": False,
            "image_hash": "sha384:dummy",
            "notes": "PoC software boundary only",
            "ts": None,
            "attestation_report": None,
            "vendor": None,
            "policy": {"allowlist_id": "poc-allowlist", "kms_release": False},
        }
    }

    snapshot = {
        "snapshot_id": snapshot_id,
        "jurisdiction": req.jurisdiction,
        "reg_version": req.reg_version,
        "as_of": now.date().isoformat(),
        "input_hashes": input_hashes_list,
        "outcomes": outcomes,
        "flags": combined_flags,
        "reviewer": None,
        "engine_version": engine_version,
        "plaintext_expanded": False,
        # Contract note: revocation.status set active even in draft snapshot per PRD
        "revocation": {"status": "active", "revoked_by": None, "reason": None, "ts": None},
        "attestation": attestation_block,
        "anchor": {"chain": "sepolia", "tx": None},
        "status": "draft",
        "hashes": {"erb": erb_hash, "results": results_hash},
        "_bundle_meta": bundle_meta,
        "_erb_rules": rules,
    }

    save_snapshot(snapshot)
    print(f"Created new snapshot: {snapshot_id}")
    print(f"Outcomes count: {len(outcomes)}")
    return {"snapshot_id": snapshot_id, "draft_snapshot": snapshot}


@app.post("/review/{snapshot_id}/override")
def add_override(snapshot_id: str, req: OverrideRequest):
    print(f"=== OVERRIDE ENDPOINT CALLED ===")
    print(f"Snapshot ID: {snapshot_id}")
    print(f"Obligation ID: {req.obligation_id}")
    print(f"To status: {req.to_status}")
    print(f"Reason: {req.reason}")
    
    snapshot = load_snapshot(snapshot_id)
    
    # Prevent overrides on signed snapshots
    if snapshot.get("status") == "active":
        print("ERROR: Cannot override signed snapshot")
        raise HTTPException(status_code=400, detail="cannot_override_signed_snapshot")
    
    # Count overrides already present
    overrides = snapshot.get("_overrides", [])
    if len(overrides) >= 3:
        raise HTTPException(status_code=400, detail="override_limit_exceeded")

    # Find outcome
    found = None
    for row in snapshot["outcomes"]:
        if row["obligation_id"] == req.obligation_id:
            found = row
            break
    if not found:
        raise HTTPException(status_code=404, detail="obligation_not_found")

    from_status = found["status"]
    to_status = req.to_status
    if to_status not in {"pass", "fail", "n/a"}:
        raise HTTPException(status_code=400, detail="invalid_status")
    if not req.reason or len(req.reason) > 200:
        raise HTTPException(status_code=400, detail="invalid_reason")

    found["status"] = to_status
    found["overridden_by"] = {"name": req.reviewer_name, "reason": req.reason}

    overrides.append(
        {
            "id": str(uuid.uuid4()),
            "snapshot_id": snapshot_id,
            "obligation_id": req.obligation_id,
            "from_status": from_status,
            "to_status": to_status,
            "reason": req.reason,
            "reviewer_name": req.reviewer_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    snapshot["_overrides"] = overrides

    # Update results_hash deterministically
    snapshot["hashes"]["results"] = sha256_hex(canonical_json_bytes(snapshot["outcomes"])).hexdigest()

    save_snapshot(snapshot)
    print(f"Override applied successfully")
    return {"ok": True, "override_count": len(overrides)}


@app.post("/review/{snapshot_id}/viewer/start", response_model=ViewerStartResponse)
def start_viewer(snapshot_id: str, req: ViewerStartRequest, request: Request):
    snapshot = load_snapshot(snapshot_id)
    if snapshot.get("status") not in {"draft", "active"}:
        raise HTTPException(status_code=400, detail="viewer_only_for_draft_or_active")
    requester_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "")
    try:
        session = start_viewer_session(snapshot, req.reviewer_name, req.device_id, requester_ip, user_agent)
    except ViewerSessionConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ViewerSessionForbidden as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except Exception as exc:
        print(f"viewer_session_failed: {exc}")
        raise HTTPException(status_code=500, detail="viewer_session_failed")
    pages = [ViewerPage(**page) for page in session.get("pages", [])]
    return ViewerStartResponse(session_id=session["session_id"], expires_at=session["expires_at"], pages=pages)


@app.get("/review/viewer/page/{session_id}/{token}")
def viewer_page(session_id: str, token: str, device_id: str, request: Request):
    requester_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "")
    try:
        path = get_page_image(session_id, token, requester_ip, device_id, user_agent)
    except ViewerSessionNotFound:
        raise HTTPException(status_code=404, detail="viewer_session_not_found")
    except ViewerSessionExpired:
        raise HTTPException(status_code=410, detail="viewer_session_expired")
    except ViewerSessionForbidden as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ViewerPageNotFound:
        raise HTTPException(status_code=404, detail="viewer_page_not_found")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/review/{snapshot_id}/sign")
def sign_snapshot(snapshot_id: str, req: SignRequest):
    print(f"=== SIGN ENDPOINT CALLED ===")
    print(f"Snapshot ID: {snapshot_id}")
    print(f"Reviewer name: {req.name}")
    print(f"License ID: {req.license_id}")
    
    snapshot = load_snapshot(snapshot_id)
    print(f"Loaded snapshot keys: {list(snapshot.keys())}")
    if "_overrides" in snapshot:
        print(f"_overrides field present: {snapshot['_overrides']}")
    
    if snapshot.get("status") == "active":
        print("Snapshot already signed")
        return JSONResponse(status_code=409, content={"detail": "already_signed"})

    normalize_and_validate_evidence(snapshot)

    print(f"Loading ED25519 keys from environment...")
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    print(f"Key loading result: key_id={key_id}, private_key={'loaded' if private_key else 'None'}, pubkey_b64={'present' if pubkey_b64 else 'None'}")
    
    if private_key is None:
        print(f"ERROR: Private key is None, raising ed25519_private_key_unset")
        raise HTTPException(status_code=500, detail="ed25519_private_key_unset")
    
    print(f"Private key successfully loaded, proceeding with signing...")

    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    attestation_text = ATTESTATION_TEMPLATE.format(
        name=req.name,
        license_id=req.license_id,
        timestamp=now_iso,
    )

    snapshot["reviewer"] = {
        "name": req.name,
        "license_id": req.license_id,
        "key_id": key_id,
        "reviewer_pubkey": pubkey_b64,
        "signed_at": now_iso,
        "attestation_text": attestation_text,
    }

    # Build signature payload BEFORE adding signature AND before anchoring
    payload_bytes = build_signature_payload(snapshot)
    print(f"Signing payload size: {len(payload_bytes)} bytes")
    print(f"Signing payload hash: {hash(payload_bytes)}")
    
    signature_b64 = sign_payload(payload_bytes, private_key)
    snapshot["reviewer"]["signature_proof"] = signature_b64

    # Anchor the snapshot AFTER signing (this is correct)
    signed_bytes = canonical_json_bytes(snapshot)
    json_sha256 = sha256_hex(signed_bytes).hexdigest()

    anchor_info = anchor_snapshot(json_sha256)
    print(f"Anchor info: {anchor_info}")
    # Preserve the deterministic structure for signature verification
    # But include the actual transaction data
    snapshot["anchor"] = {
        "chain": "sepolia", 
        "tx": anchor_info.get("tx")  # This will be None or the actual tx
    }
    # Add optional fields only if they exist
    if anchor_info.get("chain_id") is not None:
        snapshot["anchor"]["chain_id"] = anchor_info.get("chain_id")
    if anchor_info.get("dry_run"):
        snapshot["anchor"]["dry_run"] = True
        snapshot["anchor"]["reason"] = anchor_info.get("reason")
    
    print(f"Final anchor: {snapshot['anchor']}")

    snapshot["status"] = "active"
    snapshot["revocation"] = {"status": "active", "revoked_by": None, "reason": None, "ts": None}

    save_snapshot(snapshot)
    print(f"Snapshot signed successfully with SHA256: {json_sha256}")

    pdf_path = get_data_dir() / "pdf" / f"{snapshot_id}.pdf"
    verify_url = compute_verify_base(snapshot_id)
    render_pdfa_onepager(snapshot, pdf_path, verify_url=verify_url)

    notify_snapshot_signed(snapshot, verify_url)

    return {"json_sha256": json_sha256, "pdf_path": str(pdf_path), "anchor": {"tx": snapshot["anchor"].get("tx")}}


@app.get("/verify", response_model=VerifyResponse)
def verify(snapshot_id: str):
    print(f"=== VERIFY ENDPOINT CALLED ===")
    print(f"Snapshot ID: {snapshot_id}")
    
    snapshot = load_snapshot(snapshot_id)
    reviewer = snapshot.get("reviewer") or {}
    signature = reviewer.get("signature_proof")
    pubkey = reviewer.get("reviewer_pubkey")
    if not signature or not pubkey:
        print("ERROR: Signature missing")
        raise HTTPException(status_code=422, detail="signature_missing")

    # Build verification payload (must be identical to signing payload)
    payload_bytes = build_signature_payload(snapshot)
    print(f"Verification payload size: {len(payload_bytes)} bytes")
    print(f"Verification payload hash: {hash(payload_bytes)}")
    # Debug signature verification
    print(f"VERIFY DEBUG: Signature: {signature[:50]}...")  # First 50 chars
    print(f"VERIFY DEBUG: Public key: {pubkey[:50]}...")   # First 50 chars
    print(f"VERIFY DEBUG: Payload hash for verification: {hash(payload_bytes)}")
    print(f"VERIFY DEBUG: Payload length: {len(payload_bytes)}")

    # Verify signature
    verification_result = verify_signature(payload_bytes, signature, pubkey)
    print(f"VERIFY DEBUG: Verification result: {verification_result}")

    if not verification_result:
        # Check if snapshot is actually signed
        if snapshot.get("status") != "active":
            print("ERROR: Snapshot not signed")
            raise HTTPException(status_code=422, detail="snapshot_not_signed")
        else:
            # More detailed error checking to help diagnose issues
            try:
                # Check if signature and pubkey are properly base64 encoded
                import base64
                base64.b64decode(signature)
                base64.b64decode(pubkey)
                print("ERROR: Signature invalid - data may have been modified after signing")
                # Log additional debugging information
                print(f"Snapshot status: {snapshot.get('status')}")
                print(f"Has signature_proof: {'signature_proof' in (snapshot.get('reviewer') or {})}")
                if "_overrides" in snapshot:
                    print(f"Override count: {len(snapshot['_overrides'])}")
            except Exception as e:
                print(f"ERROR: Signature encoding invalid - {str(e)}")
                raise HTTPException(status_code=422, detail="signature_encoding_invalid")
            
            # If we get here, the signature and pubkey are validly encoded
            # The issue is likely with the data having been modified after signing
            raise HTTPException(status_code=422, detail="signature_invalid_data_modified")

    json_bytes = canonical_json_bytes(snapshot)
    json_sha256 = sha256_hex(json_bytes).hexdigest()
    print(f"Verification successful. SHA256: {json_sha256}")
    
    return VerifyResponse(
        json_sha256=json_sha256,
        anchor_tx=snapshot.get("anchor", {}).get("tx"),
        status=snapshot.get("status"),
        reviewer={
            "name": reviewer.get("name"),
            "license_id": reviewer.get("license_id"),
            "signed_at": reviewer.get("signed_at"),
        },
        jurisdiction=snapshot.get("jurisdiction"),
        reg_version=snapshot.get("reg_version"),
        hashes={
            "erb": snapshot.get("hashes", {}).get("erb"),
            "results": snapshot.get("hashes", {}).get("results"),
        },
        engine_version=snapshot.get("engine_version"),
    )


@app.post("/snapshots/{snapshot_id}/revoke")
def revoke(snapshot_id: str, req: RevokeRequest, authorization: Optional[str] = Header(default=None)):
    role = parse_bearer_role(authorization)
    if role not in {"reviewer", "platform_admin", "exchange_operator"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")

    snapshot = load_snapshot(snapshot_id)
    snapshot["status"] = "revoked"
    snapshot["revocation"] = {
        "status": "revoked",
        "revoked_by": req.revoked_by,
        "reason": req.reason,
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    save_snapshot(snapshot)

    notify_snapshot_revoked(snapshot, compute_verify_base(snapshot_id), req.revoked_by, req.reason)
    return {"status": "revoked"}


@app.post("/snapshots/{snapshot_id}/export_plaintext")
def export_plaintext(snapshot_id: str, request: Request, authorization: Optional[str] = Header(default=None)):
    role = parse_bearer_role(authorization)
    if role != "platform_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")

    snapshot = load_snapshot(snapshot_id)
    data_dir = get_data_dir()
    docs_dir = data_dir / "snapshots" / snapshot_id / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    uploads_root = data_dir / "uploads"
    for item in snapshot.get("input_hashes", []):
        src = uploads_root / item.get("sha256", "")
        if not src.exists():
            continue
        suffix = Path(item.get("filename", "")).suffix or ""
        dst = docs_dir / f"{item.get('sha256')}{suffix}"
        shutil.copyfile(src, dst)

    snapshot["plaintext_expanded"] = True
    export_record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "by": role,
        "ip": request.client.host if request.client else None,
    }
    snapshot.setdefault("_exports", []).append(export_record)
    save_snapshot(snapshot)

    audit_path = data_dir / "audit.log"
    with audit_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "snapshot_id": snapshot_id,
            "action": "export_plaintext",
            "record": export_record,
        }) + "\n")

    return {"status": "ok"}


@app.get("/snapshots/{snapshot_id}/bundle.zip")
def download_bundle(snapshot_id: str):
    snapshot = load_snapshot(snapshot_id)
    if snapshot.get("status") != "active":
        raise HTTPException(status_code=404, detail="snapshot_not_signed")

    data_dir = get_data_dir()
    snap_path = data_dir / "snapshots" / f"{snapshot_id}.json"
    pdf_path = data_dir / "pdf" / f"{snapshot_id}.pdf"

    if not snap_path.exists() or not pdf_path.exists():
        raise HTTPException(status_code=404, detail="artifact_missing")

    verify_url = compute_verify_base(snapshot_id)

    buf = io.BytesIO()
    with ZipFile(buf, "w") as zf:
        meta_template = snapshot.get("_bundle_meta") or {"input_hashes": snapshot.get("input_hashes", []), "encryption": {"enabled": False}}
        meta_doc = {
            "snapshot_id": snapshot_id,
            "jurisdiction": snapshot.get("jurisdiction"),
            "reg_version": snapshot.get("reg_version"),
            "engine_version": snapshot.get("engine_version"),
            "erb_hash": snapshot.get("hashes", {}).get("erb"),
            "input_hashes": snapshot.get("input_hashes", []),
            "encryption": meta_template.get("encryption", {"enabled": False}),
        }
        files_list = meta_template.get("files")
        if not files_list:
            files_list = []
            for item in snapshot.get("input_hashes", []):
                record = {"filename": item.get("filename"), "sha256": item.get("sha256")}
                if snapshot.get("plaintext_expanded"):
                    suffix = Path(item.get("filename", "")).suffix or ""
                    record["path"] = f"docs/{item.get('sha256')}{suffix}"
                files_list.append(record)
        if files_list:
            meta_doc["files"] = files_list
        erb_rules = snapshot.get("_erb_rules") or []
        results_doc = {
            "snapshot_id": snapshot_id,
            "engine_version": snapshot.get("engine_version"),
            "hashes": snapshot.get("hashes"),
            "flags": snapshot.get("flags"),
            "outcomes": snapshot.get("outcomes"),
        }

        zf.writestr("snapshot.json", canonical_json_bytes(snapshot))
        zf.writestr("meta.json", canonical_json_bytes(meta_doc))
        zf.writestr("erb.json", canonical_json_bytes(erb_rules))
        zf.writestr("results.json", canonical_json_bytes(results_doc))
        zf.write(pdf_path, arcname="snapshot.pdf")
        zf.writestr("README.txt", bundle_readme(snapshot, verify_url))

        if snapshot.get("plaintext_expanded"):
            docs_dir = data_dir / "snapshots" / snapshot_id / "docs"
            if docs_dir.exists():
                for file_path in docs_dir.glob("*"):
                    if file_path.is_file():
                        zf.write(file_path, arcname=f"docs/{file_path.name}")

    buf.seek(0)
    headers = {"Content-Disposition": f"attachment; filename={snapshot_id}_bundle.zip"}
    return StreamingResponse(buf, media_type="application/zip", headers=headers)


@app.get("/debug/keys")
def debug_keys():
    from engine.crypto import load_ed25519_keys_from_env
    key_id, private_key, pubkey_b64 = load_ed25519_keys_from_env()
    return {
        "key_id": key_id,
        "private_key_loaded": private_key is not None,
        "pubkey_b64": pubkey_b64
    }


@app.get("/debug/env")
def debug_env():
    import os
    return {
        "ED25519_KEY_ID": os.environ.get("ED25519_KEY_ID"),
        "ED25519_PRIVATE_KEY_B64": os.environ.get("ED25519_PRIVATE_KEY_B64"),
        "REVIEWER_PUBKEY_B64": os.environ.get("REVIEWER_PUBKEY_B64"),
        "DATA_DIR": os.environ.get("DATA_DIR"),
    }
