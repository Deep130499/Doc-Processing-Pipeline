-- db/schema.sql
-- SQLite schema for the document processing pipeline

CREATE TABLE IF NOT EXISTS invoices (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_id      TEXT,
    vendor          TEXT,
    vendor_matched  TEXT,
    date            TEXT,
    total           REAL,
    currency        TEXT,
    source_file     TEXT,
    status          TEXT,           -- 'validated' | 'fuzzy_match' | 'unmatched'
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS line_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    invoice_fk      INTEGER NOT NULL REFERENCES invoices(id) ON DELETE CASCADE,
    description     TEXT,
    quantity        REAL,
    unit_price      REAL,
    total           REAL
);

CREATE INDEX IF NOT EXISTS idx_invoices_vendor  ON invoices(vendor);
CREATE INDEX IF NOT EXISTS idx_invoices_date    ON invoices(date);
CREATE INDEX IF NOT EXISTS idx_invoices_status  ON invoices(status);
