# Stubs for deterministic predicate functions.
# Implementations will parse extracted text and return pass/fail/abstain with evidence labels.

import re
from typing import List, Dict, Tuple

from .evidence import make_label, sort_labels


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "anchor"


def _anchor_from_heading_or_snippet(heading: str | None, snippet: str | None) -> str:
    if heading:
        return _slugify(heading)[:60]
    if snippet:
        sample = snippet[:120].encode("utf-8")
        return hashlib.sha1(sample).hexdigest()[:16]
    return "anchor"


def _find_first(regex: re.Pattern, pages: List[Dict]) -> Tuple[int, Dict] | None:
    for p in pages:
        if regex.search(p.get("text", "")):
            return p["index"], p
    return None


def has_section(pages: List[Dict], file_sha: str, pattern: str, min_chars: int) -> Dict:
    rx = re.compile(pattern, flags=re.IGNORECASE)
    found = _find_first(rx, pages)
    if not found:
        return {"status": "abstain", "evidence": [], "notes": "section_not_found"}
    idx, page = found
    # Use next page too to approximate section length
    texts = [page.get("text", "")]
    ocr_any = bool(page.get("ocr"))
    for p in pages:
        if p["index"] == idx + 1:
            texts.append(p.get("text", ""))
            ocr_any = ocr_any or bool(p.get("ocr"))
            break
    total_len = sum(len(t) for t in texts)
    anchor_id = page.get("anchors", [{"id": "anchor"}])[0]["id"]
    label = make_label(file_sha, idx, idx + (1 if len(texts) > 1 else 0), anchor_id, ocr_any)
    if total_len >= int(min_chars):
        return {"status": "pass", "evidence": [label], "notes": ""}
    return {"status": "fail", "evidence": [label], "notes": f"len<{min_chars}"}


def contains_phrases_any(pages: List[Dict], file_sha: str, phrases: List[str]) -> Dict:
    ev: List[Dict] = []
    for p in pages:
        txt = p.get("text", "").lower()
        for ph in phrases:
            if ph.lower() in txt:
                anchor_id = p.get("anchors", [{"id": "anchor"}])[0]["id"]
                ev.append(make_label(file_sha, p["index"], p["index"], anchor_id, bool(p.get("ocr"))))
                # found at least one occurrence
                result = {"status": "fail", "evidence": sort_labels(ev), "notes": "phrase_found"}
                return result
    # No banned phrases found → pass with deterministic first-page label
    if pages:
        p0 = pages[0]
        anchor_id = p0.get("anchors", [{"id": "anchor"}])[0]["id"]
        ev = [make_label(file_sha, p0["index"], p0["index"], anchor_id, bool(p0.get("ocr")))]
        return {"status": "pass", "evidence": ev, "notes": "phrases_absent"}
    return {"status": "abstain", "evidence": [], "notes": "empty_document"}


def _extract_numeric_after_key(pages: List[Dict], key_rx: re.Pattern) -> Tuple[float, Dict] | None:
    for p in pages:
        txt = p.get("text", "")
        m = key_rx.search(txt)
        if m:
            # Find number nearby (allow commas)
            s = txt[m.end(): m.end() + 120]
            m2 = re.search(r"([0-9][0-9,\.]{0,24})", s)
            if m2:
                val = m2.group(1).replace(",", "")
                try:
                    num = float(val)
                except ValueError:
                    continue
                return num, p
    return None


def cross_doc_numeric_equal(a_pages: List[Dict], a_sha: str, b_pages: List[Dict], b_sha: str, key: str, tolerance_pct: float) -> Dict:
    key_rx = re.compile(re.escape(key), flags=re.IGNORECASE)
    a = _extract_numeric_after_key(a_pages, key_rx)
    b = _extract_numeric_after_key(b_pages, key_rx)
    if not a or not b:
        return {"status": "abstain", "evidence": [], "notes": "value_missing"}
    (aval, ap), (bval, bp) = a, b
    # Avoid div by zero
    baseline = max(abs(aval), abs(bval), 1e-12)
    pct = abs(aval - bval) / baseline * 100.0
    ev = [
        make_label(a_sha, ap["index"], ap["index"], ap.get("anchors", [{"id": "anchor"}])[0]["id"], bool(ap.get("ocr"))),
        make_label(b_sha, bp["index"], bp["index"], bp.get("anchors", [{"id": "anchor"}])[0]["id"], bool(bp.get("ocr"))),
    ]
    if pct <= tolerance_pct + 1e-9:
        return {"status": "pass", "evidence": sort_labels(ev), "notes": f"delta={pct:.3f}%"}
    return {"status": "fail", "evidence": sort_labels(ev), "notes": f"delta={pct:.3f}%"}


def sum_to_100_percent(pages: List[Dict], file_sha: str, tolerance_pct: float) -> Dict:
    # Find percentages on the first page that mentions 'use of proceeds'
    rx = re.compile(r"use\s+of\s+proceeds", re.IGNORECASE)
    found = _find_first(rx, pages)
    if not found:
        return {"status": "abstain", "evidence": [], "notes": "section_not_found"}
    idx, pg = found
    nums = [float(x) for x in re.findall(r"([0-9]+(?:\.[0-9]+)?)\s*%", pg.get("text", ""))]
    total = sum(nums)
    anchor_id = pg.get("anchors", [{"id": "anchor"}])[0]["id"]
    ev = [make_label(file_sha, idx, idx, anchor_id, bool(pg.get("ocr")))]
    if abs(total - 100.0) <= tolerance_pct + 1e-6:
        return {"status": "pass", "evidence": ev, "notes": f"sum={total:.2f}%"}
    return {"status": "fail", "evidence": ev, "notes": f"sum={total:.2f}%"}


def contains_phrases_all(pages: List[Dict], file_sha: str, phrases: List[str]) -> Dict:
    found_any = False
    ev: List[Dict] = []
    for ph in phrases:
        rx = ph.lower()
        hit = False
        for p in pages:
            txt = p.get("text", "").lower()
            if rx in txt:
                hit = True
                found_any = True
                anchor = p.get("anchors", [{"id": "anchor"}])[0]["id"]
                ev.append(make_label(file_sha, p["index"], p["index"], anchor, bool(p.get("ocr"))))
                break
        if not hit:
            # Missing one phrase → abstain (cannot prove absence deterministically here)
            return {"status": "abstain", "evidence": [], "notes": "phrase_missing"}
    if found_any:
        return {"status": "pass", "evidence": sort_labels(ev), "notes": "phrases_present"}
    return {"status": "abstain", "evidence": [], "notes": "no_phrases"}


def table_or_section_present(pages: List[Dict], file_sha: str, pattern: str, min_chars: int) -> Dict:
    # Same as has_section for PoC (no table detection here)
    return has_section(pages, file_sha, pattern, min_chars)
