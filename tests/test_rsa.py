"""Test RSA-OAEP packages and RSA-PSS verification.
Share two key pairs across the cases that need matching and wrong keys.
"""
from unittest import TestCase

from crypto import rsa
from crypto.errors import DecryptionError, InvalidInputError, InvalidKeyError

PASSPHRASE = "test-only RSA passphrase"


class RsaTests(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.private, cls.public = rsa.generate_keypair(passphrase=PASSPHRASE)
        cls.other_private, cls.other_public = rsa.generate_keypair()

    def test_T12_hybrid_round_trip_for_both_file_sizes(self) -> None:
        for size in (1024, 10 * 1024 * 1024):
            with self.subTest(size=size):
                data = b"A" * size
                blob = rsa.hybrid_encrypt(data, self.public)
                self.assertEqual(len(blob), len(data) + rsa.HYBRID_OVERHEAD)
                self.assertTrue(rsa.hybrid_decrypt(blob, self.private, PASSPHRASE) == data)

    def test_T13_wrong_private_key_or_modified_package(self) -> None:
        encrypted = rsa.hybrid_encrypt(b"test message", self.public)
        with self.assertRaises(DecryptionError) as error:
            rsa.hybrid_decrypt(encrypted, self.other_private)
        for index in (0, 1, 1 + rsa.WRAPPED_KEY_BYTES, len(encrypted) - 1):
            with self.subTest(index=index), self.assertRaises(DecryptionError) as tamper:
                changed = bytearray(encrypted)
                changed[index] ^= 1
                rsa.hybrid_decrypt(bytes(changed), self.private, PASSPHRASE)
            self.assertEqual(str(error.exception), str(tamper.exception))

    def test_T14_direct_rsa_size_limit(self) -> None:
        maximum = b"X" * 190
        blob = rsa.rsa_encrypt_direct(maximum, self.public)
        self.assertEqual(rsa.rsa_decrypt_direct(blob, self.private, PASSPHRASE), maximum)
        with self.assertRaisesRegex(InvalidInputError, "190"):
            rsa.rsa_encrypt_direct(maximum + b"X", self.public)
        for bad_blob in (b"short", b"x" * 300):
            with self.subTest(length=len(bad_blob)), self.assertRaisesRegex(InvalidInputError, "256"):
                rsa.rsa_decrypt_direct(bad_blob, self.private, PASSPHRASE)
        with self.assertRaisesRegex(InvalidInputError, "non-empty"):
            rsa.rsa_decrypt_direct(b"", self.private, PASSPHRASE)
        with self.assertRaises(DecryptionError):
            rsa.rsa_decrypt_direct(b"x" * rsa.WRAPPED_KEY_BYTES, self.private, PASSPHRASE)

    def test_T15_invalid_pem_and_passphrase(self) -> None:
        for pem in (b"garbage", self.public[:40], self.private):
            with self.subTest(pem_kind=len(pem)), self.assertRaisesRegex(InvalidKeyError, "Invalid key"):
                rsa.hybrid_encrypt(b"test message", pem)
        with self.assertRaisesRegex(InvalidKeyError, "Invalid key"):
            rsa.sign(b"test message", self.private, "wrong passphrase")
        with self.assertRaises(InvalidInputError):
            rsa.generate_keypair(bits=1024)

    def test_T16_valid_and_changed_signature_inputs(self) -> None:
        data = b"test message"
        signature = rsa.sign(data, self.private, PASSPHRASE)
        self.assertTrue(rsa.verify(data, signature, self.public))
        self.assertFalse(rsa.verify(data + b"!", signature, self.public))
        self.assertFalse(rsa.verify(data, signature[:-1], self.public))
        self.assertFalse(rsa.verify(data, signature, self.other_public))
