"""
tests/test_api.py

Integration tests for the FastAPI application.
Uses httpx.AsyncClient (via pytest-anyio) against the real app.
DB is pointed at an in-memory SQLite path for isolation.
"""

import io
import os
import pytest
from unittest.mock import patch

os.environ["DB_PATH"] = ":memory:"   # use in-memory DB for tests

from fastapi.testclient import TestClient
from api.fastapi_app import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# List invoices (empty DB)
# ---------------------------------------------------------------------------

def test_list_invoices_empty():
    response = client.get("/invoices")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


# ---------------------------------------------------------------------------
# 404 on missing invoice
# ---------------------------------------------------------------------------

def test_get_invoice_not_found():
    response = client.get("/invoices/99999")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Upload non-PDF should return 400
# ---------------------------------------------------------------------------

def test_extract_rejects_non_pdf():
    fake_file = io.BytesIO(b"this is not a pdf")
    response = client.post(
        "/extract",
        files={"file": ("invoice.txt", fake_file, "text/plain")},
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# Upload a valid PDF (mocked extraction + validation)
# ---------------------------------------------------------------------------

MOCK_EXTRACTED = {
    "invoice_id": "INV-TEST-001",
    "vendor": "Acme GmbH",
    "date": "2024-03-15",
    "total": 1750.0,
    "currency": "EUR",
    "line_items": [
        {"description": "Consulting", "quantity": 10.0, "unit_price": 125.0, "total": 1250.0},
        {"description": "License", "quantity": 1.0, "unit_price": 500.0, "total": 500.0},
    ],
    "source_file": "test.pdf",
}

MOCK_VALIDATED = {
    **MOCK_EXTRACTED,
    "validation": {
        "vendor_matched": "Acme GmbH",
        "vendor_confidence_sbert": 0.97,
        "vendor_fuzzy_score": 100,
        "total_cross_check": True,
        "status": "validated",
    },
}


@patch("api.fastapi_app.validate_invoice", return_value=MOCK_VALIDATED)
@patch("api.fastapi_app.extract_invoice", return_value=MOCK_EXTRACTED)
def test_extract_pdf_success(mock_extract, mock_validate):
    # Minimal valid PDF header (enough to pass the filename check)
    fake_pdf = io.BytesIO(b"%PDF-1.4 fake content")
    response = client.post(
        "/extract",
        files={"file": ("invoice.pdf", fake_pdf, "application/pdf")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["invoice_id"] == "INV-TEST-001"
    assert data["validation"]["status"] == "validated"
    assert "db_id" in data
