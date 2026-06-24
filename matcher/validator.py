"""
matcher/validator.py

Validates extracted invoice fields using:
  1. SBERT (sentence-transformers) — semantic vendor name matching
  2. rapidfuzz — fuzzy string matching for field consistency checks
"""

from __future__ import annotations

import os
from typing import Optional

from rapidfuzz import fuzz, process
from sentence_transformers import SentenceTransformer, util

# ---------------------------------------------------------------------------
# Known vendor list — in production this would come from a database / CSV
# ---------------------------------------------------------------------------
KNOWN_VENDORS: list[str] = [
    "Acme GmbH",
    "Acme Corporation",
    "TechSolutions AG",
    "DataPro GmbH",
    "GlobalSupply Ltd",
    "InvoiceTest Inc",
    "Deutsche Telekom AG",
    "SAP SE",
    "Bosch GmbH",
    "Siemens AG",
]

# Confidence thresholds
SBERT_THRESHOLD = 0.75       # cosine similarity
FUZZY_THRESHOLD = 80         # rapidfuzz score 0-100

# Lazy-load model so unit tests that mock it don't pay startup cost
_model: Optional[SentenceTransformer] = None
_vendor_embeddings = None


def _get_model() -> SentenceTransformer:
    global _model, _vendor_embeddings
    if _model is None:
        model_name = os.getenv("SBERT_MODEL", "all-MiniLM-L6-v2")
        _model = SentenceTransformer(model_name)
        _vendor_embeddings = _model.encode(KNOWN_VENDORS, convert_to_tensor=True)
    return _model


def match_vendor_sbert(vendor_name: str) -> dict:
    """
    Find the closest known vendor using SBERT cosine similarity.

    Returns:
        {
            "matched_vendor": str or None,
            "confidence": float,       # 0.0 – 1.0
            "method": "sbert"
        }
    """
    if not vendor_name:
        return {"matched_vendor": None, "confidence": 0.0, "method": "sbert"}

    model = _get_model()
    query_embedding = model.encode(vendor_name, convert_to_tensor=True)
    cosine_scores = util.cos_sim(query_embedding, _vendor_embeddings)[0]
    best_idx = int(cosine_scores.argmax())
    best_score = float(cosine_scores[best_idx])

    matched = KNOWN_VENDORS[best_idx] if best_score >= SBERT_THRESHOLD else None
    return {
        "matched_vendor": matched,
        "confidence": round(best_score, 4),
        "method": "sbert",
    }


def match_vendor_fuzzy(vendor_name: str) -> dict:
    """
    Fuzzy string match against known vendor list using rapidfuzz.

    Returns:
        {
            "matched_vendor": str or None,
            "fuzzy_score": int,        # 0 – 100
            "method": "fuzzy"
        }
    """
    if not vendor_name:
        return {"matched_vendor": None, "fuzzy_score": 0, "method": "fuzzy"}

    result = process.extractOne(
        vendor_name,
        KNOWN_VENDORS,
        scorer=fuzz.token_sort_ratio,
    )
    if result and result[1] >= FUZZY_THRESHOLD:
        return {
            "matched_vendor": result[0],
            "fuzzy_score": result[1],
            "method": "fuzzy",
        }
    return {"matched_vendor": None, "fuzzy_score": result[1] if result else 0, "method": "fuzzy"}


def validate_invoice(extracted: dict) -> dict:
    """
    Run full validation on an extracted invoice dict.

    Combines SBERT and fuzzy results to produce a final validation block.

    Args:
        extracted: output dict from extract_invoice()

    Returns:
        The same dict with a 'validation' key added.
    """
    vendor = extracted.get("vendor") or ""

    sbert_result = match_vendor_sbert(vendor)
    fuzzy_result = match_vendor_fuzzy(vendor)

    # Prefer SBERT if confident, fall back to fuzzy
    if sbert_result["matched_vendor"]:
        final_match = sbert_result["matched_vendor"]
        status = "validated"
    elif fuzzy_result["matched_vendor"]:
        final_match = fuzzy_result["matched_vendor"]
        status = "fuzzy_match"
    else:
        final_match = None
        status = "unmatched"

    # Basic numeric cross-check: sum of line item totals vs invoice total
    line_items = extracted.get("line_items", [])
    total = extracted.get("total")
    line_sum = sum(item.get("total") or 0 for item in line_items)
    total_match = (
        abs(line_sum - total) < 0.02         # within 2 cents
        if (total and line_sum > 0)
        else None                              # can't check — no data
    )

    extracted["validation"] = {
        "vendor_matched": final_match,
        "vendor_confidence_sbert": sbert_result["confidence"],
        "vendor_fuzzy_score": fuzzy_result["fuzzy_score"],
        "total_cross_check": total_match,
        "status": status,
    }
    return extracted
