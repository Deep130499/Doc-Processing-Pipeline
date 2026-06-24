# Automated Document Processing Pipeline

An end-to-end pipeline that extracts structured fields from PDF invoices, validates them using **SBERT** semantic matching and **fuzzy matching**, persists results into a **SQLite** database, and exposes the functionality via **FastAPI** and **Flask** REST APIs — all containerised with **Docker** and deployed via **GitHub Actions CI/CD**.

## Architecture

```
PDF Invoice
    │
    ▼
extractor/          ← pdfplumber + rule-based field extraction
    │
    ├──► matcher/   ← SBERT embeddings + fuzzy matching for validation
    │
    ▼
api/
  ├── fastapi_app.py   ← primary REST API (upload PDF → get JSON)
  └── flask_app.py     ← secondary REST API (batch query endpoint)
    │
    ▼
db/                 ← SQLite schema + persistence layer
    │
    ▼
Docker → Render/Railway (HTTPS live deployment)
```

## Features

- **PDF extraction** using `pdfplumber` with regex-based field detection (invoice number, date, vendor, line items, totals)
- **Semantic validation** using `sentence-transformers` (SBERT) to match extracted vendor names against a known vendor list
- **Fuzzy validation** using `rapidfuzz` for field-level consistency checks
- **FastAPI** endpoint: upload a PDF, receive structured JSON
- **Flask** endpoint: query stored invoices from the database
- **SQLite** persistence with full schema
- **Docker** containerisation (multi-service via docker-compose)
- **GitHub Actions** CI/CD: runs tests on every push, builds and pushes Docker image on merge to main

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/doc-processing-pipeline.git
cd doc-processing-pipeline
pip install -r requirements.txt
```

### 2. Run locally

```bash
# FastAPI (port 8000)
uvicorn api.fastapi_app:app --reload

# Flask (port 5000) — in a separate terminal
python api/flask_app.py
```

### 3. Run with Docker

```bash
docker-compose up --build
```

FastAPI → http://localhost:8000  
Flask   → http://localhost:5000

### 4. Run tests

```bash
pytest tests/ -v
```

## API Endpoints

### FastAPI

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/extract` | Upload a PDF, returns extracted + validated JSON |
| `GET`  | `/invoices` | List all stored invoices |
| `GET`  | `/invoices/{id}` | Get a single invoice by ID |
| `GET`  | `/health` | Health check |

### Flask

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/invoices` | List all stored invoices |
| `GET`  | `/invoices/search?vendor=...` | Search invoices by vendor name |
| `GET`  | `/health` | Health check |

## Example Request

```bash
curl -X POST http://localhost:8000/extract \
  -F "file=@sample_data/sample_invoice.pdf"
```

Response:
```json
{
  "invoice_id": "INV-2024-001",
  "vendor": "Acme GmbH",
  "date": "2024-03-15",
  "total": 1250.00,
  "currency": "EUR",
  "line_items": [
    {"description": "Consulting services", "quantity": 10, "unit_price": 125.00, "total": 1250.00}
  ],
  "validation": {
    "vendor_matched": "Acme GmbH",
    "vendor_confidence": 0.97,
    "fuzzy_score": 98,
    "status": "validated"
  }
}
```

## Project Structure

```
doc-processing-pipeline/
├── extractor/
│   ├── __init__.py
│   └── pdf_extractor.py      # pdfplumber-based extraction logic
├── matcher/
│   ├── __init__.py
│   └── validator.py          # SBERT + fuzzy matching validation
├── api/
│   ├── __init__.py
│   ├── fastapi_app.py        # FastAPI REST API
│   └── flask_app.py          # Flask REST API
├── db/
│   ├── __init__.py
│   ├── schema.sql            # SQLite schema
│   └── database.py           # DB connection + CRUD helpers
├── tests/
│   ├── test_extractor.py
│   ├── test_matcher.py
│   └── test_api.py
├── sample_data/
│   └── generate_sample.py    # generates a sample PDF for testing
├── .github/
│   └── workflows/
│       └── ci.yml            # GitHub Actions pipeline
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Skills Demonstrated

- Python data engineering pipeline design
- PDF parsing and structured data extraction
- NLP-based semantic matching (SBERT / sentence-transformers)
- REST API development (FastAPI + Flask)
- Docker containerisation and multi-service orchestration
- SQLite schema design and ORM-free persistence
- CI/CD automation with GitHub Actions
- Secret management via environment variables
