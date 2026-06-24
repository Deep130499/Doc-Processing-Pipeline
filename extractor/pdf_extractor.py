"""
extractor/pdf_extractor.py

Extracts structured fields from invoice PDFs using pdfplumber.
Fields: invoice_id, vendor, date, total, currency, line_items.
"""

import re
import pdfplumber
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Regex patterns for common invoice fields
# ---------------------------------------------------------------------------
PATTERNS = {
    "invoice_id": [
        r"(?:Invoice\s*(?:No|Number|#|ID)[:\s#]*)([\w\-/]+)",
        r"(?:Rechnung(?:snummer)?[:\s#]*)([\w\-/]+)",   # German
    ],
    "date": [
        r"(?:Date|Invoice Date|Datum)[:\s]*([\d]{1,2}[./\-][\d]{1,2}[./\-][\d]{2,4})",
        r"(\d{4}-\d{2}-\d{2})",                          # ISO format
    ],
    "total": [
        r"(?:Total|Grand Total|Gesamtbetrag|Amount Due)[:\s]*(?:[€$£]?\s*)([\d,]+\.?\d*)",
        r"(?:[€$£])\s*([\d,]+\.?\d*)",
    ],
    "currency": [
        r"(EUR|USD|GBP|CHF|€|\$|£)",
    ],
    "vendor": [
        r"(?:From|Vendor|Supplier|Company)[:\s]+([A-Za-z][\w\s,.\-&]+?)(?:\n|VAT|Tel|Email)",
    ],
}

CURRENCY_SYMBOLS = {"€": "EUR", "$": "USD", "£": "GBP"}


def _clean_amount(raw: str) -> Optional[float]:
    """Convert '1.250,00' or '1,250.00' to float."""
    raw = raw.strip().replace(" ", "")
    # European format: 1.250,00
    if re.match(r"^\d{1,3}(\.\d{3})*(,\d{2})?$", raw):
        raw = raw.replace(".", "").replace(",", ".")
    else:
        raw = raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _extract_field(text: str, field: str) -> Optional[str]:
    """Try each pattern for a field, return first match."""
    for pattern in PATTERNS.get(field, []):
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def _extract_line_items(text: str) -> list[dict]:
    """
    Heuristic line-item extraction.
    Looks for lines like: 'Consulting services  10  125.00  1250.00'
    """
    items = []
    # Pattern: description followed by qty, unit price, total on the same line
    pattern = re.compile(
        r"^(.+?)\s{2,}(\d+(?:\.\d+)?)\s{1,}([\d,.]+)\s{1,}([\d,.]+)$",
        re.MULTILINE,
    )
    for match in pattern.finditer(text):
        description = match.group(1).strip()
        # Skip header rows
        if any(kw in description.lower() for kw in ["description", "item", "qty", "total"]):
            continue
        qty = _clean_amount(match.group(2))
        unit_price = _clean_amount(match.group(3))
        total = _clean_amount(match.group(4))
        if description and qty is not None:
            items.append(
                {
                    "description": description,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "total": total,
                }
            )
    return items


def extract_invoice(pdf_path: str | Path) -> dict:
    """
    Main extraction function.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        dict with extracted fields. Missing fields are None.
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    full_text = ""
    pages_text = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            pages_text.append(page_text)
            full_text += page_text + "\n"

    # --- Field extraction ---
    invoice_id = _extract_field(full_text, "invoice_id")
    date = _extract_field(full_text, "date")
    vendor = _extract_field(full_text, "vendor")
    total_raw = _extract_field(full_text, "total")
    total = _clean_amount(total_raw) if total_raw else None
    currency_raw = _extract_field(full_text, "currency")
    currency = CURRENCY_SYMBOLS.get(currency_raw, currency_raw)
    line_items = _extract_line_items(full_text)

    return {
        "invoice_id": invoice_id,
        "vendor": vendor,
        "date": date,
        "total": total,
        "currency": currency,
        "line_items": line_items,
        "raw_text": full_text,          # kept for downstream validation
        "source_file": pdf_path.name,
    }
