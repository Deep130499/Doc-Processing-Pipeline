"""
sample_data/generate_sample.py

Generates a sample invoice PDF for testing the pipeline.
Requires: pip install reportlab

Usage:
    python sample_data/generate_sample.py
    → writes sample_data/sample_invoice.pdf
"""

from pathlib import Path

OUTPUT_PATH = Path(__file__).parent / "sample_invoice.pdf"


def generate():
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.pdfgen import canvas
    except ImportError:
        print("reportlab not installed. Run: pip install reportlab")
        return

    c = canvas.Canvas(str(OUTPUT_PATH), pagesize=A4)
    width, height = A4

    # Header
    c.setFont("Helvetica-Bold", 20)
    c.drawString(2 * cm, height - 3 * cm, "INVOICE")

    c.setFont("Helvetica", 11)
    y = height - 4.5 * cm
    lines = [
        "Invoice No: INV-2024-001",
        "Date: 2024-03-15",
        "",
        "From: Acme GmbH",
        "Hauptstraße 1, 10115 Berlin, Germany",
        "VAT No: DE123456789",
        "Email: billing@acme-gmbh.de",
        "",
        "To: Sample Customer AG",
        "Musterstraße 42, 20095 Hamburg",
        "",
    ]
    for line in lines:
        c.drawString(2 * cm, y, line)
        y -= 0.6 * cm

    # Table header
    y -= 0.4 * cm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(2 * cm,      y, "Description")
    c.drawString(10 * cm,     y, "Qty")
    c.drawString(13 * cm,     y, "Unit Price")
    c.drawString(16.5 * cm,   y, "Total")
    y -= 0.1 * cm
    c.line(2 * cm, y, 19 * cm, y)
    y -= 0.6 * cm

    # Line items
    c.setFont("Helvetica", 11)
    items = [
        ("Consulting services", 10, 125.00, 1250.00),
        ("Software license",     1, 500.00,  500.00),
    ]
    for desc, qty, unit, total in items:
        c.drawString(2 * cm,    y, desc)
        c.drawString(10 * cm,   y, str(qty))
        c.drawString(13 * cm,   y, f"{unit:.2f}")
        c.drawString(16.5 * cm, y, f"{total:.2f}")
        y -= 0.7 * cm

    # Total
    y -= 0.4 * cm
    c.line(2 * cm, y + 0.2 * cm, 19 * cm, y + 0.2 * cm)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(13 * cm, y - 0.3 * cm, "Total: EUR 1750.00")

    c.save()
    print(f"Sample invoice written to: {OUTPUT_PATH}")


if __name__ == "__main__":
    generate()
