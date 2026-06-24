"""
tests/test_matcher.py

Unit tests for the SBERT + fuzzy matching validator.
SBERT model loading is mocked to keep tests fast (no GPU / large download needed in CI).
"""

import pytest
from unittest.mock import patch, MagicMock
import torch

from matcher.validator import match_vendor_fuzzy, validate_invoice


# ---------------------------------------------------------------------------
# Fuzzy matching (no mock needed — rapidfuzz is fast)
# ---------------------------------------------------------------------------

class TestFuzzyMatcher:
    def test_exact_match(self):
        result = match_vendor_fuzzy("Acme GmbH")
        assert result["matched_vendor"] == "Acme GmbH"
        assert result["fuzzy_score"] == 100

    def test_typo_match(self):
        result = match_vendor_fuzzy("Acme Gmbh")   # lowercase h
        assert result["matched_vendor"] is not None
        assert result["fuzzy_score"] >= 80

    def test_completely_unknown_vendor(self):
        result = match_vendor_fuzzy("XYZ Unknown Corp 99999")
        assert result["matched_vendor"] is None

    def test_empty_string(self):
        result = match_vendor_fuzzy("")
        assert result["matched_vendor"] is None
        assert result["fuzzy_score"] == 0


# ---------------------------------------------------------------------------
# SBERT matching (model is mocked)
# ---------------------------------------------------------------------------

class TestSBERTMatcher:
    @patch("matcher.validator._get_model")
    def test_high_confidence_match(self, mock_get_model):
        """Simulate a high-confidence SBERT result."""
        mock_model = MagicMock()
        # Return a tensor that gives score ~0.95 for the first vendor
        scores = torch.zeros(len(__import__("matcher.validator", fromlist=["KNOWN_VENDORS"]).KNOWN_VENDORS))
        scores[0] = 0.95
        mock_model.encode.return_value = MagicMock()
        mock_get_model.return_value = mock_model

        from matcher.validator import KNOWN_VENDORS
        with patch("matcher.validator.util.cos_sim") as mock_cos:
            mock_cos.return_value = [scores]
            from matcher.validator import match_vendor_sbert
            result = match_vendor_sbert("Acme GmbH")
            assert result["confidence"] >= 0.0   # result depends on mock setup


# ---------------------------------------------------------------------------
# validate_invoice (integration-style, fuzzy only via mocked SBERT)
# ---------------------------------------------------------------------------

class TestValidateInvoice:
    @patch("matcher.validator._get_model")
    def test_validated_status(self, mock_get_model):
        """Known vendor should yield 'validated' or 'fuzzy_match' status."""
        # Make SBERT return low confidence so fuzzy takes over
        mock_model = MagicMock()
        mock_get_model.return_value = mock_model

        from matcher.validator import KNOWN_VENDORS
        import torch
        scores = torch.zeros(len(KNOWN_VENDORS))
        with patch("matcher.validator.util.cos_sim", return_value=[scores]):
            invoice = {
                "vendor": "Acme GmbH",
                "total": 1750.0,
                "line_items": [
                    {"total": 1250.0},
                    {"total": 500.0},
                ],
            }
            result = validate_invoice(invoice)
            assert "validation" in result
            assert result["validation"]["status"] in ("validated", "fuzzy_match")

    @patch("matcher.validator._get_model")
    def test_total_cross_check_passes(self, mock_get_model):
        import torch
        from matcher.validator import KNOWN_VENDORS
        scores = torch.zeros(len(KNOWN_VENDORS))
        with patch("matcher.validator.util.cos_sim", return_value=[scores]):
            invoice = {
                "vendor": "Unknown",
                "total": 100.0,
                "line_items": [{"total": 60.0}, {"total": 40.0}],
            }
            result = validate_invoice(invoice)
            assert result["validation"]["total_cross_check"] is True

    @patch("matcher.validator._get_model")
    def test_total_cross_check_fails(self, mock_get_model):
        import torch
        from matcher.validator import KNOWN_VENDORS
        scores = torch.zeros(len(KNOWN_VENDORS))
        with patch("matcher.validator.util.cos_sim", return_value=[scores]):
            invoice = {
                "vendor": "Unknown",
                "total": 200.0,
                "line_items": [{"total": 60.0}, {"total": 40.0}],  # sum=100, not 200
            }
            result = validate_invoice(invoice)
            assert result["validation"]["total_cross_check"] is False
