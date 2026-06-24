"""
api/fastapi_app.py

Primary REST API built with FastAPI.
Endpoints:
  POST /extract          — upload a PDF, get structured + validated JSON back
  GET  /invoices         — list all stored invoices
  GET  /invoices/{id}    — retrieve a single invoice with line items
  GET  /health           — health check
"""

import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from db.database import get_all_invoices, get_invoice_by_pk, init_db, save_invoice
from extractor.pdf_extractor import extract_invoice
from matcher.validator import validate_invoice

app = FastAPI(
    title="Document Processing Pipeline",
    description="Extract, validate, and store structured data from PDF invoices.",
    version="1.0.0",
)


@app.on_event("startup")
def startup_event():
    """Initialise DB on startup."""
    init_db()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok", "service": "fastapi"}


# ---------------------------------------------------------------------------
# Extract endpoint
# ---------------------------------------------------------------------------

@app.post("/extract", tags=["Invoices"])
async def extract(file: UploadFile = File(...)):
    """
    Upload a PDF invoice. Returns extracted and validated fields,
    and persists the result to the database.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    # Write upload to a temp file (pdfplumber needs a real path)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        extracted = extract_invoice(tmp_path)
        validated = validate_invoice(extracted)
        # Remove raw_text before persisting / returning (can be large)
        validated.pop("raw_text", None)
        pk = save_invoice(validated)
        validated["db_id"] = pk
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        tmp_path.unlink(missing_ok=True)

    return JSONResponse(content=validated)


# ---------------------------------------------------------------------------
# List / detail endpoints
# ---------------------------------------------------------------------------

@app.get("/invoices", tags=["Invoices"])
def list_invoices():
    """Return all stored invoices (summary, no line items)."""
    return get_all_invoices()


@app.get("/invoices/{invoice_id}", tags=["Invoices"])
def get_invoice(invoice_id: int):
    """Return a single invoice with its line items."""
    invoice = get_invoice_by_pk(invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    return invoice


# ---------------------------------------------------------------------------
# Run directly (development)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.fastapi_app:app", host="0.0.0.0", port=8000, reload=True)
