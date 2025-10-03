from __future__ import annotations

import io
import textwrap
from datetime import datetime
from pathlib import Path
from typing import List

from PIL import Image, ImageDraw, ImageFont


DEFAULT_DPI = 150
FONT = ImageFont.load_default()


def _apply_watermark(image: Image.Image, watermark_text: str) -> Image.Image:
    if not watermark_text:
        return image
    if image.mode != "RGBA":
        image = image.convert("RGBA")
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    padding = 16
    bbox = draw.textbbox((0, 0), watermark_text, font=FONT)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = max(padding, image.width - text_width - padding)
    y = max(padding, image.height - text_height - padding)
    draw.rectangle(
        (x - 8, y - 8, x + text_width + 8, y + text_height + 8),
        fill=(0, 0, 0, 120),
    )
    draw.text((x, y), watermark_text, font=FONT, fill=(255, 255, 255, 220))
    combined = Image.alpha_composite(image, overlay)
    return combined.convert("RGB")


def render_pdf_pages(path: Path, watermark_text: str, dpi: int = DEFAULT_DPI) -> List[Image.Image]:
    images: List[Image.Image] = []
    try:
        import fitz  # PyMuPDF
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("pymupdf_not_installed") from exc

    doc = fitz.open(path.as_posix())
    for page in doc:
        pix = page.get_pixmap(dpi=dpi)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        images.append(_apply_watermark(img, watermark_text))
    return images


def render_docx_pages(path: Path, watermark_text: str) -> List[Image.Image]:
    # Reuse text extraction to maintain deterministic chunking
    from engine.extract.docx_extract import extract_docx

    doc = extract_docx(path)
    pages = []
    for page in doc.get("pages", []):
        text = page.get("text", "")
        img = Image.new("RGB", (1240, 1754), color="white")
        draw = ImageDraw.Draw(img)
        x, y = 40, 40
        line_height = FONT.getbbox("A")[3] + 6
        for paragraph in text.split("\n"):
            if not paragraph.strip():
                y += line_height
                continue
            for line in textwrap.wrap(paragraph, width=90):
                draw.text((x, y), line, fill="black", font=FONT)
                y += line_height
                if y > img.height - 120:
                    break
            if y > img.height - 120:
                break
        pages.append(_apply_watermark(img, watermark_text))
    if not pages:
        img = Image.new("RGB", (1240, 1754), color="white")
        pages.append(_apply_watermark(img, watermark_text))
    return pages
