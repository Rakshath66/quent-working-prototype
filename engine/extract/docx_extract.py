from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List


def _normalize(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"\s+", " ", s)
    return s.strip()


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "anchor"


def _anchor_from_text(text: str) -> str:
    import hashlib

    head = text[:120].encode("utf-8", "ignore")
    return hashlib.sha1(head).hexdigest()[:16]


def extract_docx(path: Path, page_paragraphs: int = 40) -> Dict:
    pages: List[Dict] = []
    try:
        import docx  # python-docx
    except Exception as exc:  # pragma: no cover - env dependent
        raise RuntimeError("docx_extraction_missing_dependency") from exc

    try:
        doc = docx.Document(path.as_posix())
        para_texts: List[str] = []

        for para in doc.paragraphs:
            txt = para.text or ""
            if not txt.strip():
                continue
            para_texts.append(txt)

        # Simple pagination: group paragraphs deterministically
        if not para_texts:
            para_texts = [""]
    except Exception as e:
        # If we can't load the document, return empty content
        print(f"Warning: Could not load DOCX file {path}: {e}")
        return {"pages": [{"index": 1, "text": "", "anchors": [{"id": "empty"}], "ocr": False}]}

    i = 0
    page_index = 1
    while i < len(para_texts):
        chunk = para_texts[i:i + page_paragraphs]
        raw = "\n".join(chunk)
        txt = _normalize(raw)
        first_line = next((l for l in chunk if l.strip()), "")
        anchor = _slugify(first_line) if first_line else _anchor_from_text(txt)
        pages.append({
            "index": page_index,
            "text": txt,
            "anchors": [{"id": anchor, "offset": 0}],
            "ocr": False,
        })
        i += page_paragraphs
        page_index += 1

    return {"pages": pages}

