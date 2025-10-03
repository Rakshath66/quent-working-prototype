from __future__ import annotations

import io


def generate_qr_png(data: str) -> bytes:
    """Return PNG bytes for a QR code encoding `data` using segno.

    segno + pypng are pure-Python and avoid native build issues on Windows.
    """

    try:
        import segno
    except ImportError as exc:  # pragma: no cover - env dependent
        raise RuntimeError("segno not installed; cannot generate QR code") from exc

    qr = segno.make(data, micro=False)
    buf = io.BytesIO()
    # Write PNG via pypng backend (installed via 'pypng')
    qr.save(buf, kind="png", scale=6, border=2)
    return buf.getvalue()

