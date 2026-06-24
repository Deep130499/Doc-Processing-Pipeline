"""
tests/test_extractor.py

Unit tests for the PDF extraction module.
Uses a synthetic text block to test regex patterns without requiring a real PDF.
"""

import pytest
from unittest.mock import patch, MagicMock
from extractor.pdf_extractor import (
    _clean_amount,
    _extract_field,
    _extract_line_items,
)

# ---------------------------------------------------------------------------
# _clean_amount
# ---------------------------------------------------------------------------

class TestCleanAmount:
    def test_plain_float(self):
        assert _clean_amount("1250.00") == 1250.0

    def test_european_format(self):
        assert _clean_amount("1.250,00") == 1250.0

    def test_comma_thousands(self):
        assert _clean_amount("1,250.00") == 1250.0

    def test_integer_string(self):
        assert _clean_amount("500") == 500.0

    def test_invalid_returns_none(self):
        assert _clean_amount("N/A") is None


# ---------------------------------------------------------------------------
# _extract_field
# ---------------------------------------------------------------------------

SAMPLE_TEXT = """
INVOICE

Invoice No: INV-2024-001
Date: 2024-03-15
From: Acme GmbH
VAT No: DE123456789

Description         Qty    Unit Price    Total
Consulting services  10     125.00        1250.00
Software license      1     500.00         500.00

Total: EUR 1750.00
"""

class TestExtractField:
    def test_invoice_id(self):
        result = _extract_field(SAMPLE_TEXT, "invoice_id")
        assert result == "INV-2024-001"

    def test_date_iso(self):
        result = _extract_field(SAMPLE_TEXT, "date")
        assert "2024-03-15" in result

    def test_total(self):
        result = _extract_field(SAMPLE_TEXT, "total")
        assert result is not None
        assert "1750" in result

    def test_currency(self):
        result = _extract_field(SAMPLE_TEXT, "currency")
        assert result == "EUR"

    def test_missing_field_returns_none(self):
        result = _extract_field("No useful content here", "invoice_id")
        assert result is None


# ---------------------------------------------------------------------------
# _extract_line_items
# ---------------------------------------------------------------------------

class TestExtractLineItems:
    def test_finds_two_items(self):
        items = _extract_line_items(SAMPLE_TEXT)
        assert len(items) == 2

    def test_first_item_description(self):
        items = _extract_line_items(SAMPLE_TEXT)
        assert "Consulting" in items[0]["description"]

    def test_first_item_quantity(self):
        items = _extract_line_items(SAMPLE_TEXT)
        assert items[0]["quantity"] == 10.0

    def test_first_item_total(self):
        items = _extract_line_items(SAMPLE_TEXT)
        assert items[0]["total"] == 1250.0
