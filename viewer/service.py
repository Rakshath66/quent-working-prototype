from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from viewer.image_render import render_docx_pages, render_pdf_pages

DEFAULT_TTL = 30 * 60


class ViewerSessionError(Exception):
    pass


class ViewerSessionConflict(ViewerSessionError):
    pass


class ViewerSessionForbidden(ViewerSessionError):
    pass


class ViewerSessionExpired(ViewerSessionError):
    pass


class ViewerSessionNotFound(ViewerSessionError):
    pass


class ViewerPageNotFound(ViewerSessionError):
    pass


def _ttl_seconds() -> int:
    try:
        return max(300, int(os.environ.get("VIEWER_TTL_SECONDS", DEFAULT_TTL)))
    except ValueError:
        return DEFAULT_TTL


def _sessions_root() -> Path:
    base = Path(os.environ.get("DATA_DIR", "./data")).resolve() / "viewer_sessions"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _uploads_root() -> Path:
    base = Path(os.environ.get("DATA_DIR", "./data")).resolve() / "uploads"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _cleanup_expired() -> None:
    now = time.time()
    for meta_path in _sessions_root().glob("*/session.json"):
        try:
            with meta_path.open("r", encoding="utf-8") as fh:
                meta = json.load(fh)
        except Exception:
            continue
        expires_at = meta.get("expires_at_epoch", 0)
        if expires_at and expires_at < now:
            shutil.rmtree(meta_path.parent, ignore_errors=True)


def _iter_sessions(snapshot_id: str) -> List[Dict]:
    sessions: List[Dict] = []
    for meta_path in _sessions_root().glob("*/session.json"):
        try:
            with meta_path.open("r", encoding="utf-8") as fh:
                meta = json.load(fh)
        except Exception:
            continue
        if meta.get("snapshot_id") == snapshot_id:
            meta["_path"] = meta_path
            sessions.append(meta)
    return sessions


def _watermark_text(reviewer_name: str, ip: str) -> str:
    ts = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    return f"{reviewer_name} | {ip} | {ts}"


def _device_fingerprint(reviewer_name: str, device_id: str, ip: str, user_agent: str) -> str:
    payload = f"{reviewer_name}|{device_id}|{ip}|{user_agent}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _write_audit_line(session_dir: Path, entry: Dict) -> None:
    audit_path = session_dir / "audit.jsonl"
    with audit_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, default=str) + "\n")


def start_session(snapshot: Dict, reviewer_name: str, device_id: str, request_ip: str, user_agent: str) -> Dict:
    if not device_id:
        raise ViewerSessionForbidden("device_id_required")
    _cleanup_expired()
    ttl = _ttl_seconds()
    existing = _iter_sessions(snapshot["snapshot_id"])
    now = time.time()
    device_fp = _device_fingerprint(reviewer_name, device_id, request_ip, user_agent or "")
    for meta in existing:
        expires_at = meta.get("expires_at_epoch", 0)
        if expires_at > now:
            if meta.get("device_id") != device_id:
                raise ViewerSessionConflict("active_session_on_another_device")
            if meta.get("ip") != request_ip:
                raise ViewerSessionConflict("active_session_from_different_ip")
            if meta.get("device_fp") != device_fp:
                raise ViewerSessionConflict("device_fingerprint_mismatch")
            meta["expires_at_epoch"] = now + ttl
            meta["expires_at"] = datetime.fromtimestamp(meta["expires_at_epoch"], tz=timezone.utc).isoformat()
            save_meta = {k: v for k, v in meta.items() if not k.startswith("_")}
            with meta["_path"].open("w", encoding="utf-8") as fh:
                json.dump(save_meta, fh, ensure_ascii=False, indent=2)
            return {
                "session_id": meta.get("session_id"),
                "expires_at": meta.get("expires_at"),
                "pages": [
                    {
                        "token": page["token"],
                        "file_sha": page.get("file_sha"),
                        "filename": page.get("filename"),
                        "page_index": page.get("page_index"),
                    }
                    for page in meta.get("pages", [])
                ],
            }

    session_id = secrets.token_urlsafe(16)
    session_dir = _sessions_root() / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    pages_dir = session_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    (session_dir / "audit.jsonl").write_text("", encoding="utf-8")

    watermark = _watermark_text(reviewer_name, request_ip)
    pages_meta: List[Dict] = []
    uploads_root = _uploads_root()
    for item in snapshot.get("input_hashes", []):
        filename = item.get("filename")
        file_sha = item.get("sha256")
        if not filename or not file_sha:
            continue
        src = uploads_root / file_sha
        if not src.exists():
            continue
        ext = Path(filename).suffix.lower()
        if ext == ".pdf":
            images = render_pdf_pages(src, watermark)
        elif ext == ".docx":
            images = render_docx_pages(src, watermark)
        else:
            continue
        for idx, img in enumerate(images, start=1):
            token = secrets.token_urlsafe(12)
            out_path = pages_dir / f"{file_sha}_{idx:04d}.png"
            img.save(out_path, format="PNG")
            pages_meta.append(
                {
                    "token": token,
                    "relative_path": str(out_path.relative_to(session_dir)),
                    "file_sha": file_sha,
                    "filename": filename,
                    "page_index": idx,
                }
            )

    expires_at_epoch = now + ttl
    meta = {
        "session_id": session_id,
        "snapshot_id": snapshot["snapshot_id"],
        "device_id": device_id,
        "device_fp": device_fp,
        "ip": request_ip,
        "user_agent": user_agent,
        "reviewer_name": reviewer_name,
        "created_at": datetime.fromtimestamp(now, tz=timezone.utc).isoformat(),
        "expires_at": datetime.fromtimestamp(expires_at_epoch, tz=timezone.utc).isoformat(),
        "expires_at_epoch": expires_at_epoch,
        "pages": pages_meta,
        "audit_log": "audit.jsonl",
    }
    with (session_dir / "session.json").open("w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)

    return {
        "session_id": session_id,
        "expires_at": meta["expires_at"],
        "pages": [
            {
                "token": page["token"],
                "file_sha": page.get("file_sha"),
                "filename": page.get("filename"),
                "page_index": page.get("page_index"),
            }
            for page in pages_meta
        ],
    }


def _load_meta(session_id: str) -> Dict:
    meta_path = _sessions_root() / session_id / "session.json"
    if not meta_path.exists():
        raise ViewerSessionNotFound
    with meta_path.open("r", encoding="utf-8") as fh:
        meta = json.load(fh)
    meta["_path"] = meta_path
    return meta


def get_page_image(session_id: str, token: str, request_ip: str, device_id: str, user_agent: str) -> Path:
    meta = _load_meta(session_id)
    expires_at = meta.get("expires_at_epoch", 0)
    now = time.time()
    if expires_at and expires_at < now:
        shutil.rmtree(meta["_path"].parent, ignore_errors=True)
        raise ViewerSessionExpired
    if meta.get("ip") != request_ip:
        raise ViewerSessionForbidden("ip_mismatch")
    if meta.get("device_id") != device_id:
        raise ViewerSessionForbidden("device_mismatch")
    expected_fp = meta.get("device_fp")
    actual_fp = _device_fingerprint(meta.get("reviewer_name", ""), device_id, request_ip, user_agent or "")
    if expected_fp and actual_fp != expected_fp:
        raise ViewerSessionForbidden("device_fingerprint_mismatch")
    for page in meta.get("pages", []):
        if page.get("token") == token:
            path = meta["_path"].parent / page["relative_path"]
            if path.exists():
                _write_audit_line(
                    meta["_path"].parent,
                    {
                        "ts": datetime.now(timezone.utc).isoformat(),
                        "token": token,
                        "file_sha": page.get("file_sha"),
                        "page_index": page.get("page_index"),
                        "ip": request_ip,
                        "device_fp": expected_fp,
                    },
                )
                return path
    raise ViewerPageNotFound