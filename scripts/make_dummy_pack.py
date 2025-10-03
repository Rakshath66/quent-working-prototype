#!/usr/bin/env python3
import os
from pathlib import Path


def make_whitepaper_pdf(path: Path) -> None:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4

    y = h - 60
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "Whitepaper")
    y -= 30

    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Risk Factors")
    y -= 20
    c.setFont("Helvetica", 10)
    risk_text = (
        "There are significant risks associated with digital assets. "
        "".join(["Market volatility and regulatory changes may impact results. "] * 50)
    )
    for line in risk_text.split(" "):
        if y < 80:
            c.showPage(); y = h - 60
        c.drawString(50, y, line)
        y -= 12

    c.showPage()
    y = h - 60
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Governance")
    y -= 20
    c.setFont("Helvetica", 10)
    gov_text = (
        "Governance is performed by a council with published procedures. "
        "Token holders may vote. The DAO governance process is documented. " * 15
    )
    for chunk in gov_text.split(" "):
        if y < 80:
            c.showPage(); y = h - 60
        c.drawString(50, y, chunk)
        y -= 12

    c.showPage()
    y = h - 60
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Use of Proceeds")
    y -= 20
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "Use of proceeds: 50% dev 50% ops")
    y -= 20
    c.setFont("Helvetica-Bold", 14)
    c.drawString(50, y, "Disclosures")
    y -= 20
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "Total supply 1,000,000 tokens")
    y -= 14
    c.drawString(50, y, "We may reference a stablecoin peg for pricing")
    y -= 14
    c.drawString(50, y, "Risk of loss is present; capital at risk")
    y -= 14
    c.drawString(50, y, "This contains forward-looking statements; not a guarantee; results may vary; actual results may differ")
    y -= 14
    c.drawString(50, y, "Custody by XYZ Custodian with hot 20% and cold 80% storage")
    y -= 14
    c.drawString(50, y, "Issuer: Example Holdings LLC (United States)")

    c.save()


def make_tokenomics_xlsx(path: Path) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Tokenomics"
    ws.append(["Metric", "Value"]) 
    ws.append(["Total supply", "1,000,000"]) 
    ws.append(["Team allocation", "20%"])
    ws.append(["Founder allocation", "10%"])
    ws.append(["Vesting schedule", "Linear over 24 months with lockup period"])
    wb.save(path)


def make_aml_docx(path: Path) -> None:
    from docx import Document

    doc = Document()
    doc.add_heading("AML/KYC Policy", level=1)
    doc.add_paragraph("This Anti-Money Laundering and Know Your Customer policy outlines controls.")
    doc.add_paragraph("We reference OFAC and United Nations sanctions screening.")
    doc.add_paragraph("Complaint handling: contact support@example.com or helpdesk portal.")
    doc.save(path)


def main():
    outdir = Path("tests/fake_pack").resolve()
    outdir.mkdir(parents=True, exist_ok=True)
    make_whitepaper_pdf(outdir / "whitepaper.pdf")
    make_tokenomics_xlsx(outdir / "tokenomics.xlsx")
    make_aml_docx(outdir / "aml_kyc_policy.docx")
    print("Wrote:")
    for p in sorted(outdir.iterdir()):
        print(" -", p)


if __name__ == "__main__":
    main()

