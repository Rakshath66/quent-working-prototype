import hashlib
import json
from typing import Any, Optional


def canonical_json_bytes(obj: Any) -> bytes:
    """Deterministic JSON encoding: UTF-8, sorted keys, compact separators."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256_hex(initial: Optional[bytes] = None) -> "hashlib._Hash":
    h = hashlib.sha256()
    if initial is not None:
        h.update(initial)
    return h

