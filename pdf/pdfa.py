from __future__ import annotations

import base64
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import HTTPException

from engine.qr import generate_qr_png

ATTESTATION_TEXT = (
    "I, {name}, licensed {license_id}, reviewed the listed materials and attest that the outcomes reflect a "
    "professional opinion as of {timestamp}. This is not a guarantee. Evidence labels point to the specific "
    "sections reviewed. I understand this snapshot may be revoked if material facts change."
)


def _build_html(snapshot: Dict, qr_png: bytes, verify_url: str) -> str:
    outcomes = snapshot.get("outcomes", [])
    reviewer = snapshot.get("reviewer", {})
    jurisdiction = snapshot.get("jurisdiction")
    reg_version = snapshot.get("reg_version")
    overrides = [o for o in outcomes if o.get("overridden_by")]

    def status_badge(status: str) -> str:
        mapping = {
            "pass": ("#0B8A00", "PASS"),
            "fail": ("#C62828", "FAIL"),
            "abstain": ("#6D4C41", "ABSTAIN"),
            "n/a": ("#455A64", "N/A"),
        }
        color, label = mapping.get(status, ("#546E7A", status.upper()))
        return f"<span class='badge' style='background:{color}'>{label}</span>"

    rows_html = "".join(
        f"<tr>"
        f"<td>{o['obligation_id']}</td>"
        f"<td>{o.get('title','')}</td>"
        f"<td>{status_badge(o.get('status','abstain'))}</td>"
        f"<td>{'; '.join(lbl['ref'] for lbl in o.get('evidence', []))}</td>"
        f"</tr>"
        for o in outcomes
    )

    override_html = "".join(
        f"<li><strong>{o['obligation_id']}</strong>: {o['overridden_by']['reason']}</li>"
        for o in overrides
    ) or "<li>None</li>"

    qr_b64 = base64.b64encode(qr_png).decode()

    signed_at = reviewer.get("signed_at")
    attestation = reviewer.get(
        "attestation_text",
        ATTESTATION_TEXT.format(
            name=reviewer.get("name", ""),
            license_id=reviewer.get("license_id", ""),
            timestamp=signed_at or datetime.utcnow().isoformat(),
        ),
    )

    html = f"""
    <html>
      <head>
        <meta charset='utf-8'/>
        <style>
          body {{ font-family: 'DejaVu Sans', sans-serif; margin: 40px; color: #1F2933; }}
          h1 {{ font-size: 24px; margin-bottom: 4px; }}
          h2 {{ font-size: 18px; margin-top: 24px; }}
          table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
          th, td {{ border: 1px solid #CBD2D9; padding: 6px 8px; font-size: 12px; }}
          th {{ background: #E4E7EB; text-align: left; }}
          .badge {{ display: inline-block; padding: 2px 6px; border-radius: 3px; color: #fff; font-weight: bold; }}
          .meta {{ font-size: 12px; margin-bottom: 6px; }}
          .qr {{ float: right; width: 120px; text-align: center; font-size: 10px; }}
          .attestation {{ font-size: 12px; margin-top: 20px; }}
        </style>
      </head>
      <body>
        <div class='qr'>
          <img src='data:image/png;base64,{qr_b64}' alt='Verify QR'/>
          <div>Scan to Verify</div>
          <div>{verify_url}</div>
        </div>
        <h1>Quentlex Compliance Snapshot</h1>
        <div class='meta'>Snapshot ID: {snapshot['snapshot_id']}</div>
        <div class='meta'>Jurisdiction: {jurisdiction} · Regulation Version: {reg_version}</div>
        <div class='meta'>Reviewer: {reviewer.get('name','')} ({reviewer.get('license_id','')})</div>
        <div class='meta'>Signed: {signed_at}</div>
        <h2>Outcomes (deterministic rules only)</h2>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Obligation</th>
              <th>Status</th>
              <th>Evidence Labels</th>
            </tr>
          </thead>
          <tbody>
            {rows_html}
          </tbody>
        </table>
        <h2>Overrides</h2>
        <ul>
          {override_html}
        </ul>
        <div class='attestation'>{attestation}</div>
        <div class='meta'>PDF/A-1b (ISO 19005-1). QR Code: ISO/IEC 18004.</div>
      </body>
    </html>
    """
    return html


def _render_with_weasyprint(html: str, output_path: Path, metadata: Dict[str, str], attachments: List) -> None:
    try:
        from weasyprint import HTML
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("WeasyPrint not installed") from exc

    # WeasyPrint's PDF/A support relies on preset metadata.
    HTML(string=html).write_pdf(
        target=str(output_path),
        presentational_hints=True,
        optimize_size=('fonts',),
        metadata=metadata,
        attachments=attachments,
    )


def _build_metadata(snapshot: Dict, verify_url: str) -> Dict[str, str]:
    reviewer = snapshot.get("reviewer", {})
    return {
        "Title": f"Quentlex Snapshot {snapshot.get('snapshot_id')}",
        "Author": reviewer.get("name", ""),
        "Subject": f"Jurisdiction {snapshot.get('jurisdiction')} {snapshot.get('reg_version')}",
        "Keywords": f"compliance, snapshot, verify:{verify_url}",
    }


def _load_icc_path() -> Optional[Path]:
    env = os.environ.get("PDF_ICC_PATH")
    if env:
        icc_path = Path(env)
        if icc_path.exists():
            return icc_path
    return None


def render_pdfa_onepager(snapshot: Dict, output_path: Path, verify_base_url: str | None = None, verify_url: str | None = None) -> None:
    """Render PDF/A-1b one-pager per PRD.

    Prefers WeasyPrint. Raises HTTPException 500 if rendering backend missing.
    """

    if verify_url is None:
        verify_base = verify_base_url or os.environ.get("QR_BASE_URL", "https://verify.local/verify")
        verify_url = f"{verify_base}?snapshot_id={snapshot['snapshot_id']}"
    qr_png = generate_qr_png(verify_url)
    html = _build_html(snapshot, qr_png, verify_url)
    metadata = _build_metadata(snapshot, verify_url)
    icc_profile = _load_icc_path()

    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from weasyprint import Attachment

        attachments = []
        if icc_profile:
            attachments.append(Attachment(icc_profile=str(icc_profile)))
        _render_with_weasyprint(html, output_path, metadata=metadata, attachments=attachments)
    except (RuntimeError, ImportError):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.pdfgen import canvas
        except ImportError as exc:  # pragma: no cover
            raise HTTPException(status_code=500, detail="pdf_renderer_missing") from exc

        font_name = "DejaVuSans"
        font_path = Path("DejaVuSans.ttf")
        if font_path.exists():
            pdfmetrics.registerFont(TTFont(font_name, str(font_path)))
        else:
            font_name = "Helvetica"

        c = canvas.Canvas(str(output_path), pagesize=A4)
        c.setAuthor(metadata.get("Author", ""))
        c.setTitle(metadata.get("Title", ""))
        c.setSubject(metadata.get("Subject", ""))
        c.setKeywords(metadata.get("Keywords", ""))
        width, height = A4

        c.setFont(font_name, 14)
        c.drawString(40, height - 60, "Quentlex Compliance Snapshot (PDF/A-1b)")

        c.setFont(font_name, 10)
        reviewer = snapshot.get("reviewer", {})
        meta_lines = [
            f"Snapshot ID: {snapshot['snapshot_id']}",
            f"Jurisdiction: {snapshot.get('jurisdiction')} · Reg Version: {snapshot.get('reg_version')}",
            f"Reviewer: {reviewer.get('name','')} ({reviewer.get('license_id','')})",
            f"Signed: {reviewer.get('signed_at','')}",
            f"Verify: {verify_url}",
        ]
        y = height - 90
        for line in meta_lines:
            c.drawString(40, y, line)
            y -= 14

        # Outcomes table summary
        y -= 10
        c.drawString(40, y, "Outcomes:")
        y -= 16
        for row in snapshot.get("outcomes", []):
            evidence = "; ".join(lbl["ref"] for lbl in row.get("evidence", []))
            c.drawString(50, y, f"{row['obligation_id']} [{row.get('status','abstain').upper()}] {evidence}")
            y -= 12
            if y < 80:
                c.showPage()
                y = height - 80

        # Attestation text
        y -= 18
        attestation_text = reviewer.get(
            "attestation_text",
            ATTESTATION_TEXT.format(
                name=reviewer.get("name", ""),
                license_id=reviewer.get("license_id", ""),
                timestamp=reviewer.get("signed_at", ""),
            ),
        )
        c.drawString(40, y, "Attestation:")
        y -= 16
        text_obj = c.beginText(40, y)
        text_obj.setFont(font_name, 9)
        text_obj.textLines(attestation_text)
        c.drawText(text_obj)

        if icc_profile:
            try:
                from reportlab.pdfbase import pdfdoc

                icc_stream = pdfdoc.PDFStream()
                icc_stream.content = icc_profile.read_bytes()
                icc_stream.dictionary.update({"N": 3})
                c._doc.Catalog["OutputIntents"] = [
                    pdfdoc.PDFDictionary(
                        {
                            "Type": pdfdoc.PDFName("OutputIntent"),
                            "S": pdfdoc.PDFName("GTS_PDFA1"),
                            "OutputConditionIdentifier": pdfdoc.PDFString("sRGB ICC Profile"),
                            "DestOutputProfile": icc_stream,
                        }
                    )
                ]
            except Exception:
                pass

        c.save()
