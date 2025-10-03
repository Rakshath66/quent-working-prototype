from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Dict, List
import zipfile


def extract_xlsx(path: Path) -> Dict:
    try:
        from openpyxl import load_workbook
    except Exception as exc:  # pragma: no cover - dependency
        raise RuntimeError("openpyxl_not_installed") from exc

    try:
        with path.open("rb") as fh:
            data = BytesIO(fh.read())
        wb = load_workbook(filename=data, data_only=True)
    except (zipfile.BadZipFile, ValueError) as e:
        # Handle corrupted or invalid XLSX files specifically
        print(f"Warning: Invalid XLSX file format {path}: {e}")
        return {"pages": [{"index": 1, "text": "", "anchors": [{"id": "empty"}], "ocr": False}]}
    except Exception as e:
        # If we can't load the workbook for any other reason, return empty content
        print(f"Warning: Could not load XLSX file {path}: {e}")
        return {"pages": [{"index": 1, "text": "", "anchors": [{"id": "empty"}], "ocr": False}]}

    pages: List[Dict] = []
    page_index = 1
    for sheet in wb.worksheets:
        rows = []
        for row in sheet.iter_rows(values_only=True):
            cells = [str(cell).strip() if cell is not None else "" for cell in row]
            if any(cells):
                rows.append(" | ".join(cells))
        text = "\n".join(rows)
        pages.append({
            "index": page_index,
            "text": text,
            "anchors": [{"id": sheet.title.lower().replace(" ", "-"), "offset": 0}],
            "ocr": False,
        })
        page_index += 1
    if not pages:
        pages.append({"index": 1, "text": "", "anchors": [{"id": "sheet"}], "ocr": False})
    return {"pages": pages}