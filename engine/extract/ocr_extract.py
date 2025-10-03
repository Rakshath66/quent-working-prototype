from __future__ import annotations

from typing import Optional


def ocr_png_bytes(png_bytes: bytes, lang: str = "eng") -> str:
    try:
        import pytesseract  # type: ignore
        from PIL import Image
        import io
    except Exception as exc:  # pragma: no cover - env dependent
        raise RuntimeError("tesseract_or_pillow_missing") from exc

    img = Image.open(io.BytesIO(png_bytes))
    txt = pytesseract.image_to_string(img, lang=lang) or ""
    return txt

