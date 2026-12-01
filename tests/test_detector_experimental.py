"""Verify experimental PII detector dataset splits, interface compatibility, and robustness.
Uses synthetic/anonymized inputs and skips experimental-artifact checks if absent.
"""
import json
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch

import joblib

from ai import detector
from crypto.errors import InvalidInputError
from crypto.hashing import MAX_FILE_BYTES
from training.train_detector import read_review_set

GRETEL_SPLITS = Path("data/processed/pii_gretel_splits.jsonl")
EXP_MODEL = Path("data/processed/experiments/detector_model_exp.joblib")


class ExperimentalDetectorTests(TestCase):
    @skipUnless(GRETEL_SPLITS.is_file(), "Prepared Gretel PII splits are required")
    def test_gretel_splits_have_no_document_or_text_leakage(self) -> None:
        rows = [json.loads(line) for line in GRETEL_SPLITS.read_text(encoding="utf-8").splitlines() if line]
        by_split = {sp: [r for r in rows if r["split"] == sp] for sp in ("train", "val", "test")}
        for sp in ("train", "val", "test"):
            self.assertTrue(by_split[sp])

        docs = {sp: {r["doc_id"] for r in by_split[sp]} for sp in ("train", "val", "test")}
        texts = {sp: {" ".join(r["text"].casefold().split()) for r in by_split[sp]} for sp in ("train", "val", "test")}
        self.assertTrue(docs["train"].isdisjoint(docs["val"]))
        self.assertTrue(docs["train"].isdisjoint(docs["test"]))
        self.assertTrue(docs["val"].isdisjoint(docs["test"]))
        self.assertTrue(texts["train"].isdisjoint(texts["val"]))
        self.assertTrue(texts["train"].isdisjoint(texts["test"]))
        self.assertTrue(texts["val"].isdisjoint(texts["test"]))

        review_texts = {" ".join(r.text.casefold().split()) for r in read_review_set()}
        for sp in ("train", "val", "test"):
            self.assertTrue(texts[sp].isdisjoint(review_texts))

    @skipUnless(EXP_MODEL.is_file(), "Experimental PII detector model is required")
    def test_experimental_model_compatible_and_robust(self) -> None:
        self.assertLess(EXP_MODEL.stat().st_size, MAX_FILE_BYTES)
        model = joblib.load(EXP_MODEL)
        self.assertTrue(callable(getattr(model, "predict_proba", None)))
        self.assertEqual(set(model.classes_), set(detector.RISK_LEVELS))

        with patch("ai.detector.load_model", return_value=model):
            # Multiple phone & email formats
            for text in (
                "Call 01123456789 or email user.name+tag@sub.example.co.uk",
                "Reach +20 1512345678, backup a_b@domain.org",
            ):
                rep = detector.analyze(text)
                self.assertIn(rep.level, ("medium", "high"))
                self.assertTrue(any(f.kind in ("phone", "email") for f in rep.findings))

            # Arabic digits & mixed Arabic-English text
            mixed = "الرقم السري password: TestValue99 والبطاقة ٤٥٣٩ ١٤٨٨ ٠٣٤٣ ٦٤٦٧"
            rep_mixed = detector.analyze(mixed)
            self.assertEqual(rep_mixed.level, "high")
            self.assertEqual({f.kind for f in rep_mixed.findings}, {"password", "credit_card"})

            # Punctuation/spacing variations & multiple entities
            multi = "Email:\t test@example.org;\nMobile:  01234567890\nCard: 4539-1488-0343-6467"
            rep_multi = detector.analyze(multi)
            self.assertEqual(rep_multi.level, "high")
            self.assertEqual({f.kind for f in rep_multi.findings}, {"email", "phone", "credit_card"})

            # Benign text & benign 16-digit order number
            rep_low = detector.analyze("Order 1234567890123456 arrived on Tuesday with 12 boxes.")
            self.assertEqual(rep_low.level, "low")
            self.assertEqual(rep_low.findings, [])

            # Long text (> 5000 chars)
            long_text = ("The quarterly inventory review is scheduled for room 12. " * 100).strip()
            rep_long = detector.analyze(long_text)
            self.assertEqual(rep_long.level, "low")

            # Edge case: whitespace-only
            with self.assertRaises(InvalidInputError):
                detector.analyze("   \n\t  ")
