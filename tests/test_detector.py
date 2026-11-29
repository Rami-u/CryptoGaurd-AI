"""Check detector patterns and their risk levels using synthetic examples.
Keep secret values in the test inputs and out of the returned findings.
"""
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from ai.detector import MODEL_NAME, RISK_LEVELS, _fuse_levels, analyze
from ai.model_loader import MODEL_DIR, ModelUnavailableError
from crypto.errors import InvalidInputError


class DetectorTests(TestCase):
    def test_T20_luhn_card_and_wrong_last_digit(self) -> None:
        for valid in ("4539148803436467", "4539-1488-0343-6467", "4539  1488 0343 6467"):
            with self.subTest(grouping=len(valid)):
                report = analyze(valid)
                self.assertEqual(report.level, "high")
                self.assertEqual([f.kind for f in report.findings], ["credit_card"])
        self.assertFalse(analyze("4539148803436468").findings)

    def test_T20_card_span_excludes_adjacent_numbers(self) -> None:
        for prefix, card, suffix in (
            ("Card ", "4539148803436467", " 2 items"),
            ("Pay ", "4539 1488 0343 6467", " 5 times"),
            ("Card ", "4539-1488-0343-6467", " 2 items"),
            ("Card ", "0 4539148803436467", " total"),
        ):
            with self.subTest(card_style=len(card)):
                original = prefix + card + suffix
                report = analyze(original)
                self.assertEqual(report.level, "high")
                spans = [(f.start, f.end) for f in report.findings if f.kind == "credit_card"]
                self.assertEqual(spans, [(len(prefix), len(prefix) + len(card))])

    def test_T21_order_number_fails_luhn(self) -> None:
        report = analyze("Order 1234567890123456")
        self.assertEqual(report.level, "low")
        self.assertEqual(report.findings, [])

    def test_T22_national_id_date_and_governorate(self) -> None:
        for number in ("29913310112345", "29902310112345", "29912319912345"):
            with self.subTest(number=number):
                self.assertNotIn("national_id", [f.kind for f in analyze(number).findings])
        self.assertIn("national_id", [f.kind for f in analyze("29912310112345").findings])

    def test_T23_password_and_meeting(self) -> None:
        high = analyze("password: abc123")
        self.assertEqual(high.level, "high")
        self.assertEqual(high.reasons, ["Password disclosure"])
        self.assertNotIn("abc123", repr(high))
        self.assertEqual(analyze("Meeting tomorrow at 5 in the library").level, "low")

    def test_arabic_digit_offsets(self) -> None:
        for card in ("٤٥٣٩١٤٨٨٠٣٤٣٦٤٦٧", "۴۵۳۹۱۴۸۸۰۳۴۳۶۴۶۷"):
            original = f"🔒 رقم: {card} ٢ مرة."
            finding = analyze(original).findings[0]
            self.assertEqual(original[finding.start:finding.end], card)
            self.assertEqual(finding.kind, "credit_card")

    def test_T24_fusion_keeps_rule_floor_and_requires_confidence(self) -> None:
        self.assertEqual(_fuse_levels("high", {"low": 0.99}), "high")
        self.assertEqual(_fuse_levels("low", {"high": 0.59}), "low")
        self.assertEqual(_fuse_levels("low", {"high": 0.60}), "high")

    def test_T24_analyze_keeps_high_rule_with_a_low_model_prediction(self) -> None:
        model = Mock(classes_=["high", "low", "medium"])
        model.predict_proba.return_value = [[0.02, 0.97, 0.01]]
        with patch("ai.detector.load_model", return_value=model):
            report = analyze("password: abc123")
        self.assertEqual((report.level, report.ml_level), ("high", "low"))
        self.assertEqual(report.ml_probabilities["low"], 0.97)
        self.assertEqual(report.reasons, ["Password disclosure"])

    def test_T24_analyze_raises_risk_with_confident_context(self) -> None:
        model = Mock(classes_=["high", "low", "medium"])
        model.predict_proba.return_value = [[0.84, 0.1, 0.06]]
        with patch("ai.detector.load_model", return_value=model):
            report = analyze("The portal unlock phrase is blueorchid.")
        self.assertEqual((report.level, report.ml_level), ("high", "high"))
        self.assertFalse(report.findings)
        self.assertIn("The text classifier found high-risk context.", report.reasons)

    def test_T24_unavailable_detector_uses_rules(self) -> None:
        with patch("ai.detector.load_model", side_effect=ModelUnavailableError("test model unavailable")):
            report = analyze("password: abc123")
        self.assertEqual((report.level, report.ml_level, report.ml_probabilities), ("high", None, {}))

    @skipUnless((MODEL_DIR / MODEL_NAME).is_file(), "A trained detector model is required")
    def test_T24_verified_model_returns_probabilities(self) -> None:
        report = analyze("My password is hunter2.")
        self.assertIn(report.ml_level, RISK_LEVELS)
        self.assertEqual(set(report.ml_probabilities), set(RISK_LEVELS))
        self.assertAlmostEqual(sum(report.ml_probabilities.values()), 1.0)

    def test_contact_and_key_patterns(self) -> None:
        contacts = analyze("Contact test@example.org or +20 1012345678.")
        self.assertEqual(contacts.level, "medium")
        self.assertEqual([f.kind for f in contacts.findings], ["email", "phone"])
        self.assertEqual(analyze("-----BEGIN ENCRYPTED PRIVATE KEY-----").findings[0].kind, "private_key")
        self.assertEqual(analyze("AKIA" + "0" * 16).findings[0].kind, "api_key")

    def test_empty_input_has_a_field_error(self) -> None:
        with self.assertRaisesRegex(InvalidInputError, "Text"):
            analyze("  ")
