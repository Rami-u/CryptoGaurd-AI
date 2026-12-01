"""Cover each recommendation and invalid option from the specification.
Use small risk reports so the policy can be tested independently.
"""
from unittest import TestCase

from ai.detector import Finding, RiskReport
from ai.recommender import recommend
from crypto.errors import InvalidInputError


class RecommenderTests(TestCase):
    def test_T26_all_policy_rows(self) -> None:
        cases = [
            ("store", "low", None, "aes-256-gcm", "AES", "optional"),
            ("store", "medium", None, "aes-256-gcm", "AES", "tampering"),
            ("store", "high", None, "aes-256-gcm", "AES", "tampering"),
            ("send", "low", None, "none", "Smart Scan", "optional"),
            ("send", "medium", None, "rsa-hybrid", "RSA", "recipient"),
            ("send", "high", None, "rsa-hybrid", "RSA", "recipient"),
        ]
        verification = (
            ("accidental", "sha-256", "corruption"),
            ("tampering", "hmac-sha256", "shared secret"),
            ("author", "rsa-pss", "private-key owner"),
        )
        cases.extend(
            ("verify", risk, goal, algorithm, "Hash / Sign", phrase)
            for risk in ("low", "medium", "high")
            for goal, algorithm, phrase in verification
        )
        for intent, risk, goal, algorithm, tab, phrase in cases:
            with self.subTest(intent=intent, risk=risk, goal=goal):
                result = recommend(RiskReport(risk, [], None, {}, []), intent, goal)
                self.assertEqual((result.algorithm, result.tab), (algorithm, tab))
                self.assertIn(phrase, result.rationale)
        self.assertTrue(any("Medium" in item for item in recommend(RiskReport("high", [], None, {}, []), "store").warnings))

    def test_T26_invalid_choices(self) -> None:
        report = RiskReport("low", [], None, {}, [])
        for intent, goal in (("hide", None), ("verify", None), ("verify", "invalid"), ("store", "author")):
            with self.subTest(intent=intent, goal=goal), self.assertRaises(InvalidInputError):
                recommend(report, intent, goal)
        with self.assertRaisesRegex(InvalidInputError, "Risk"):
            recommend(RiskReport("urgent", [], None, {}, []), "store")
        with self.assertRaisesRegex(InvalidInputError, "Risk"):
            recommend("not-a-report", "store")  # type: ignore[arg-type]

    def test_context_warnings_for_findings_borderline_ml_and_verify(self) -> None:
        findings = [
            Finding("credit_card", 0, 16, "high", "Valid credit card number"),
            Finding("email", 20, 36, "medium", "Email address"),
        ]
        verify_rec = recommend(RiskReport("high", findings, "high", {}, []), "verify", "author")
        self.assertTrue(any("credit card, email" in w for w in verify_rec.warnings))
        self.assertTrue(any("does not encrypt" in w for w in verify_rec.warnings))

        borderline = recommend(RiskReport("low", [], "high", {"high": 0.55, "low": 0.45}, []), "send")
        self.assertEqual(borderline.algorithm, "none")
        self.assertTrue(any("below the confidence threshold" in w for w in borderline.warnings))

        self.assertEqual(
            recommend(RiskReport("medium", findings, None, {}, []), "store"),
            recommend(RiskReport("medium", findings, None, {}, []), "store"),
        )
