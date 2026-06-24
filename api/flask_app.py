"""
api/flask_app.py

Secondary REST API built with Flask.
Endpoints:
  GET /health                        — health check
  GET /invoices                      — list all invoices
  GET /invoices/search?vendor=...    — search by vendor name
  GET /invoices/<id>                 — single invoice with line items
"""

import os
from flask import Flask, jsonify, request

from db.database import (
    get_all_invoices,
    get_invoice_by_pk,
    init_db,
    search_invoices_by_vendor,
)

app = Flask(__name__)


@app.before_request
def setup():
    """Ensure DB is initialised before the first request."""
    init_db()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "flask"})


# ---------------------------------------------------------------------------
# Invoices
# ---------------------------------------------------------------------------

@app.get("/invoices")
def list_invoices():
    """Return all stored invoices."""
    return jsonify(get_all_invoices())


@app.get("/invoices/search")
def search_invoices():
    """
    Search invoices by vendor name.
    Query param: ?vendor=<name>
    """
    vendor = request.args.get("vendor", "").strip()
    if not vendor:
        return jsonify({"error": "Missing 'vendor' query parameter."}), 400
    results = search_invoices_by_vendor(vendor)
    return jsonify(results)


@app.get("/invoices/<int:invoice_id>")
def get_invoice(invoice_id: int):
    """Return a single invoice with line items."""
    invoice = get_invoice_by_pk(invoice_id)
    if not invoice:
        return jsonify({"error": "Invoice not found."}), 404
    return jsonify(invoice)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
