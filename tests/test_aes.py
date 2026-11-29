"""Check the AES package and its uniform authentication failure.
One test uses all PBKDF2 rounds and smaller cases use a patched count.
"""
from base64 import b64decode, b64encode
from unittest import TestCase
from unittest.mock import patch

from crypto import aes
from crypto.errors import DecryptionError, InvalidInputError

PASSWORD = "test-only sample password"
ERROR = "Decryption failed: wrong key or the data was modified"


class AesTests(TestCase):
    def test_T07_unicode_round_trip_with_real_iterations(self) -> None:
        self.assertEqual(aes.PBKDF2_ITERATIONS, 600_000)
        message = "Hello, مرحبا 🌍"
        self.assertEqual(aes.decrypt_text(aes.encrypt_text(message, PASSWORD), PASSWORD), message)
        with self.assertRaises(InvalidInputError):
            aes.encrypt_text("", PASSWORD)

    def test_T08_wrong_password(self) -> None:
        with patch.object(aes, "PBKDF2_ITERATIONS", 8):
            encrypted = aes.encrypt_text("sensitive sample text", PASSWORD)
            with self.assertRaises(DecryptionError) as error:
                aes.decrypt_text(encrypted, "wrong test password")
        self.assertEqual(str(error.exception), ERROR)

    def test_T09_each_package_part_is_authenticated(self) -> None:
        with patch.object(aes, "PBKDF2_ITERATIONS", 8):
            blob = aes.encrypt_bytes(b"test data", PASSWORD)
            nonce_index = len(aes.VERSION) + aes.SALT_BYTES
            indexes = {
                "version": 0,
                "salt": len(aes.VERSION),
                "nonce": nonce_index,
                "ciphertext": nonce_index + aes.NONCE_BYTES,
                "tag": len(blob) - 1,
            }
            for name, index in indexes.items():
                with self.subTest(part=name):
                    altered = bytearray(blob)
                    altered[index] ^= 1
                    with self.assertRaises(DecryptionError) as error:
                        aes.decrypt_bytes(bytes(altered), PASSWORD)
                    self.assertEqual(str(error.exception), ERROR)

    def test_T10_different_salt_and_nonce(self) -> None:
        with patch.object(aes, "PBKDF2_ITERATIONS", 8):
            first = aes.encrypt_text("same message", PASSWORD)
            second = aes.encrypt_text("same message", PASSWORD)
            salt_end = len(aes.VERSION) + aes.SALT_BYTES
            nonce_end = salt_end + aes.NONCE_BYTES
            self.assertNotEqual(first, second)
            self.assertNotEqual(b64decode(first)[1:salt_end], b64decode(second)[1:salt_end])
            self.assertNotEqual(b64decode(first)[salt_end:nonce_end], b64decode(second)[salt_end:nonce_end])
            self.assertEqual(aes.decrypt_text(first, PASSWORD), "same message")
            self.assertEqual(aes.decrypt_text(second, PASSWORD), "same message")

    def test_T11_invalid_base64_and_truncation(self) -> None:
        with patch.object(aes, "PBKDF2_ITERATIONS", 8):
            blob = aes.encrypt_bytes(b"test data", PASSWORD)
            truncated = b64encode(blob[:aes.PACKAGE_OVERHEAD]).decode("ascii")
            for token in ("not base64!", truncated):
                with self.subTest(token=token), self.assertRaises(DecryptionError) as error:
                    aes.decrypt_text(token, PASSWORD)
                self.assertEqual(str(error.exception), ERROR)

    def test_binary_limit_and_password_validation(self) -> None:
        with patch.object(aes, "MAX_FILE_BYTES", 2):
            with self.assertRaises(InvalidInputError):
                aes.encrypt_bytes(b"too large", PASSWORD)
        with self.assertRaisesRegex(InvalidInputError, "Password"):
            aes.encrypt_bytes(b"data", "")
