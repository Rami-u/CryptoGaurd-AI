"""Check the errors that the controller can show safely.
Decryption failures share one user-facing message.
"""
from unittest import TestCase

from crypto.errors import CryptoError, DecryptionError, InvalidInputError, InvalidKeyError


class ErrorTests(TestCase):
    def test_display_messages_and_base_class(self) -> None:
        self.assertIsInstance(InvalidInputError("Text is required"), CryptoError)
        self.assertIsInstance(InvalidKeyError(), CryptoError)
        self.assertEqual(str(InvalidKeyError()), "Invalid key")
        self.assertIsInstance(DecryptionError(), CryptoError)
        self.assertEqual(str(DecryptionError()), "Decryption failed: wrong key or the data was modified")
