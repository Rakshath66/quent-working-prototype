from __future__ import annotations

from typing import Dict, List


def make_label(file_sha: str, p_start: int, p_end: int, anchor_id: str, ocr_any: bool) -> Dict:
    ref = f"{file_sha}:p{p_start}-{p_end}:#{anchor_id}"
    return {"ref": ref, "ocr": bool(ocr_any)}


def sort_labels(labels: List[Dict]) -> List[Dict]:
    return sorted(labels, key=lambda x: x.get("ref", ""))

