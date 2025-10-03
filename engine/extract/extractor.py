from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List
import zipfile

from .pdf_extract import extract_pdf
from .docx_extract import extract_docx
from .xlsx_extract import extract_xlsx


@dataclass(frozen=True)
class FileRef:
    filename: str
    sha256: str


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def extract(files: List[FileRef], data_dir: Path, ocr_lang: str = "eng") -> List[Dict]:
    """Return a list of DocExtract dicts for the provided files.

    Each dict: { 'file_sha256': <sha>, 'pages': [ {index, text, anchors[], ocr} ] }
    """
    uploads = data_dir / "uploads"
    outputs: List[Dict] = []
    for f in files:
        key = f.sha256
        path = uploads / key
        if not path.exists():
            raise FileNotFoundError(f"uploaded_file_missing: {key}")
        # Verify SHA-256 deterministically
        actual = _compute_sha256(path)
        if actual != key:
            raise ValueError("sha256_mismatch")

        ext = os.path.splitext(f.filename.lower())[1]
        doc: Dict
        if ext in {".pdf"}:
            doc = extract_pdf(path, ocr_lang=ocr_lang)
        elif ext in {".docx"}:
            doc = extract_docx(path)
        elif ext in {".xlsx", ".xlsm"}:
            try:
                doc = extract_xlsx(path)
            except zipfile.BadZipFile as e:
                # Handle corrupted or invalid XLSX files specifically
                print(f"Warning: Invalid XLSX file format {path}: {e}")
                doc = {"pages": [{"index": 1, "text": "", "anchors": [{"id": "empty"}], "ocr": False}]}
            except Exception as e:
                # If we can't load the workbook for any other reason, return empty content
                print(f"Warning: Could not load XLSX file {path}: {e}")
                doc = {"pages": [{"index": 1, "text": "", "anchors": [{"id": "empty"}], "ocr": False}]}
        elif ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
            # Treat as single-page OCR-only document
            from .ocr_extract import ocr_png_bytes
            text = ocr_png_bytes(path.read_bytes(), lang=ocr_lang)
            doc = {
                "pages": [
                    {
                        "index": 1,
                        "text": text,
                        "anchors": [{"id": "image", "offset": 0}],
                        "ocr": True,
                    }
                ]
            }
        else:
            # Unsupported for PoC
            doc = {"pages": []}

        doc["file_sha256"] = key
        outputs.append(doc)
    return outputs