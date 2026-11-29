"""Check the minimum-length override and the trained model when present.
The dataset-specific case skips if no verified model has been generated.
"""
from unittest import TestCase, skipUnless
from unittest.mock import patch

from ai.model_loader import MODEL_DIR
from ai.password_model import MODEL_NAME, assess
from crypto.errors import InvalidInputError


class PasswordTests(TestCase):
    def test_T25_short_password_is_always_weak(self) -> None:
        for password in ("123456", "x", "Ab#6xyz"):
            with self.subTest(length=len(password)):
                result = assess(password)
                self.assertEqual(result.label, "weak")
                self.assertEqual(result.score, 1.0)
                self.assertTrue(result.hints)

    def test_T25_common_variants_override_the_model(self) -> None:
        with patch("ai.password_model.load_model") as load_model:
            for password in ("P@ssw0rd!", "Passw0rd123", "Letmein!!"):
                with self.subTest(length=len(password)):
                    result = assess(password)
                    self.assertEqual((result.label, result.score), ("weak", 1.0))
                    self.assertTrue(result.hints)
            load_model.assert_not_called()

    @skipUnless((MODEL_DIR / MODEL_NAME).is_file(), "A trained password model is required")
    def test_T25_long_passphrase_is_strong(self) -> None:
        result = assess("Nile-Coffee-Train-92!")
        self.assertEqual(result.label, "strong")
        self.assertTrue(0.0 <= result.score <= 1.0)

    def test_password_type_is_validated(self) -> None:
        with self.assertRaisesRegex(InvalidInputError, "Password"):
            assess(None)
