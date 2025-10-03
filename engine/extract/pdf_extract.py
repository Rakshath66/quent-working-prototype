from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


def _normalize(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _heading_candidate(lines: List[str]) -> str | None:
    for line in lines:
        t = line.strip()
        if not t:
            continue
        if 5 <= len(t) <= 120:
            # Heuristics: mostly uppercase or title-like
            letters = [c for c in t if c.isalpha()]
            if letters:
                upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
                if upper_ratio >= 0.6:
                    return t
            # Fallback: first non-empty line
            return t
    return None


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "anchor"


def _anchor_from_text(text: str) -> str:
    head = text[:120].encode("utf-8", "ignore")
    import hashlib

    return hashlib.sha1(head).hexdigest()[:16]


def extract_pdf(path: Path, ocr_lang: str = "eng") -> Dict:
    """Return a DocExtract-like dict.

    Structure:
      { 'file_sha256': <sha>, 'pages': [ { 'index': i, 'text': str, 'anchors': [{id, offset}], 'ocr': bool } ] }
    """
    pages: List[Dict] = []
    used_ocr = False

    # Try PyMuPDF first
    try:
        import fitz  # type: ignore

        doc = fitz.open(path.as_posix())
        for i in range(doc.page_count):
            page = doc.load_page(i)
            raw = page.get_text("text", sort=True) or ""
            txt = _normalize(raw)
            ocr_flag = False
            if len(txt) < 10:
                # OCR fallback per page
                try:
                    pix = page.get_pixmap(dpi=200)
                    img_bytes = pix.tobytes("png")
                    from .ocr_extract import ocr_png_bytes

                    txt_ocr = ocr_png_bytes(img_bytes, lang=ocr_lang)
                    txt = _normalize(txt_ocr)
                    ocr_flag = True
                    used_ocr = True
                except Exception:
                    # keep textual content as-is
                    pass
            lines = [l for l in (raw or txt).splitlines() if l.strip()]
            heading = _heading_candidate(lines)
            anchor = _slugify(heading) if heading else _anchor_from_text(txt)
            pages.append({
                "index": i + 1,
                "text": txt,
                "anchors": [{"id": anchor, "offset": 0}],
                "ocr": bool(ocr_flag),
            })
        return {"pages": pages}
    except Exception:
        # Fallback to pdfminer.six
        try:
            from pdfminer.high_level import extract_text  # type: ignore

            raw_all = extract_text(path.as_posix()) or ""
            # We lose exact page splits; best-effort split on \f
            chunks = raw_all.split("\f") if "\f" in raw_all else [raw_all]
            for i, chunk in enumerate(chunks, start=1):
                txt = _normalize(chunk)
                lines = [l for l in chunk.splitlines() if l.strip()] or [txt]
                heading = _heading_candidate(lines)
                anchor = _slugify(heading) if heading else _anchor_from_text(txt)
                pages.append({
                    "index": i,
                    "text": txt,
                    "anchors": [{"id": anchor, "offset": 0}],
                    "ocr": False,
                })
            return {"pages": pages}
        except Exception as exc:  # pragma: no cover - env dependent
            # If all extraction methods fail, return empty content
            print(f"Warning: Could not extract PDF file {path}: {exc}")
            return {"pages": [{"index": 1, "text": "", "anchors": [{"id": "empty"}], "ocr": False}]}

