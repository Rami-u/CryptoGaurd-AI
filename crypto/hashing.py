"""Hash data with SHA-256 and authenticate it with HMAC.
Read files a chunk at a time and compare digests without early exits.
"""
import hashlib
import hmac
from string import hexdigits

from crypto.errors import InvalidInputError

# Stream files in 64 KiB chunks to keep memory usage small.
CHUNK_BYTES = 64 * 1024
# Apply the same offline app file limit to hashing and the controller.
MAX_FILE_BYTES = 50 * 1024 * 1024
# Each SHA-256 digest byte is represented by two hex digits.
HEX_LENGTH = hashlib.sha256().digest_size * 2


def _check_data(data: bytes) -> None:
    if not isinstance(data, bytes):
        raise InvalidInputError("Data must be bytes")


def _expected_digest(expected_hex: str) -> str:
    if isinstance(expected_hex, str):
        normalized = expected_hex.strip().lower()
        if len(normalized) == HEX_LENGTH and all(c in hexdigits for c in normalized):
            return normalized
    raise InvalidInputError(f"Expected digest must have {HEX_LENGTH} hex characters")


def sha256_hex(data: bytes) -> str:
    _check_data(data)
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    if not isinstance(path, str) or not path:
        raise InvalidInputError("Choose a readable file")
    digest = hashlib.sha256()
    total_bytes = 0
    try:
        with open(path, "rb") as file:
            while chunk := file.read(CHUNK_BYTES):
                total_bytes += len(chunk)
                if total_bytes > MAX_FILE_BYTES:
                    raise InvalidInputError("File must be at most 50 MB")
                digest.update(chunk)
    except (OSError, ValueError):
        raise InvalidInputError("Choose a readable file") from None
    return digest.hexdigest()


def verify_sha256(data: bytes, expected_hex: str) -> bool:
    # A checksum detects accidental change when the expected digest is trusted.
    return hmac.compare_digest(sha256_hex(data), _expected_digest(expected_hex))


def verify_sha256_file(path: str, expected_hex: str) -> bool:
    return hmac.compare_digest(sha256_file(path), _expected_digest(expected_hex))


def hmac_sha256_hex(data: bytes, key: bytes) -> str:
    _check_data(data)
    if not isinstance(key, bytes) or not key:
        raise InvalidInputError("HMAC key must be non-empty bytes")
    # A secret key lets HMAC detect edits even when anyone can hash the data.
    return hmac.new(key, data, hashlib.sha256).hexdigest()


def hmac_verify(data: bytes, key: bytes, expected_hex: str) -> bool:
    return hmac.compare_digest(hmac_sha256_hex(data, key), _expected_digest(expected_hex))
