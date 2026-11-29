"""Test streamed SHA-256 and keyed integrity checks.
Use only synthetic test messages and keys.
"""
from pathlib import Path
from tempfile import NamedTemporaryFile
from unittest import TestCase

from crypto import hashing
from crypto.errors import InvalidInputError


class HashingTests(TestCase):
    def test_T17_sha256_vectors_and_file(self) -> None:
        abc_digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        empty_digest = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        self.assertEqual(hashing.sha256_hex(b"abc"), abc_digest)
        self.assertEqual(hashing.sha256_hex(b""), empty_digest)
        self.assertTrue(hashing.verify_sha256(b"abc", "  " + abc_digest.upper() + "\n"))
        data = b"a" * (hashing.CHUNK_BYTES + 1)
        with NamedTemporaryFile(dir=".", delete=False) as file:
            path = Path(file.name)
            file.write(data)
        try:
            self.assertEqual(hashing.sha256_file(str(path)), hashing.sha256_hex(data))
        finally:
            path.unlink()

    def test_T18_checksum_and_hmac_have_different_guarantees(self) -> None:
        original = b"Demo balance: 100"
        edited = b"Demo balance: 900"
        key = b"test-only integrity key"
        trusted_tag = hashing.hmac_sha256_hex(original, key)
        self.assertTrue(hashing.verify_sha256(edited, hashing.sha256_hex(edited)))
        self.assertTrue(hashing.hmac_verify(original, key, trusted_tag))
        self.assertFalse(hashing.hmac_verify(edited, key, trusted_tag))

    def test_T19_wrong_key_or_changed_message(self) -> None:
        tag = hashing.hmac_sha256_hex(b"demo", b"test-key")
        self.assertFalse(hashing.hmac_verify(b"demo", b"another-test-key", tag))
        self.assertFalse(hashing.hmac_verify(b"edited", b"test-key", tag))

    def test_reports_invalid_fields(self) -> None:
        with self.assertRaisesRegex(InvalidInputError, "digest"):
            hashing.verify_sha256(b"abc", "invalid")
        with self.assertRaisesRegex(InvalidInputError, "HMAC key"):
            hashing.hmac_sha256_hex(b"data", b"")
        with self.assertRaisesRegex(InvalidInputError, "file"):
            hashing.sha256_file("")
