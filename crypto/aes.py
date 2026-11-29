"""Encrypt text and bytes with password-based AES-256-GCM.
A versioned package carries the random salt and nonce for decryption.
"""
import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from crypto.errors import DecryptionError, InvalidInputError
from crypto.hashing import MAX_FILE_BYTES

# A slow derivation makes each password guess more expensive.
PBKDF2_ITERATIONS = 600_000
# A fresh 128-bit salt separates keys derived from the same password.
SALT_BYTES = 16
# AES-GCM uses 96-bit nonces and a 128-bit authentication tag.
NONCE_BYTES = 12
TAG_BYTES = 16
# AES-256 uses a 32-byte key.
KEY_BYTES = 32
# The version identifies this package format.
VERSION = b"\x01"
_HEADER_BYTES = len(VERSION) + SALT_BYTES
_PREFIX_BYTES = _HEADER_BYTES + NONCE_BYTES
PACKAGE_OVERHEAD = _PREFIX_BYTES + TAG_BYTES


def _encode(value: str, field: str) -> bytes:
    if not isinstance(value, str) or not value:
        raise InvalidInputError(f"{field} must be a non-empty string")
    try:
        return value.encode("utf-8")
    except UnicodeEncodeError:
        raise InvalidInputError(f"{field} must be valid UTF-8 text") from None


def _check_bytes(data: bytes, maximum: int, field: str) -> None:
    if not isinstance(data, bytes) or not data:
        raise InvalidInputError(f"{field} must be non-empty bytes")
    if len(data) > maximum:
        raise InvalidInputError("Data must fit the 50 MB file limit")


def _derive_key(password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(), length=KEY_BYTES, salt=salt, iterations=PBKDF2_ITERATIONS,
    )
    return kdf.derive(_encode(password, "Password"))


def encrypt_text(plaintext: str, password: str) -> str:
    if isinstance(plaintext, str) and len(plaintext) > MAX_FILE_BYTES:
        raise InvalidInputError("Text must fit the 50 MB file limit")
    blob = encrypt_bytes(_encode(plaintext, "Text"), password)
    return base64.b64encode(blob).decode("ascii")


def decrypt_text(token: str, password: str) -> str:
    if not isinstance(token, str) or not token:
        raise InvalidInputError("Encrypted text must be a non-empty string")
    max_token_chars = 4 * ((MAX_FILE_BYTES + PACKAGE_OVERHEAD + 2) // 3)
    if len(token) > max_token_chars:
        raise InvalidInputError("Encrypted text must fit the 50 MB file limit")
    try:
        blob = base64.b64decode(token, validate=True)
        return decrypt_bytes(blob, password).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        raise DecryptionError() from None


def encrypt_bytes(data: bytes, password: str) -> bytes:
    _check_bytes(data, MAX_FILE_BYTES, "Plaintext")
    salt = os.urandom(SALT_BYTES)
    nonce = os.urandom(NONCE_BYTES)
    header = VERSION + salt
    # AAD binds the version and salt to the ciphertext and tag.
    ciphertext_and_tag = AESGCM(_derive_key(password, salt)).encrypt(nonce, data, header)
    return header + nonce + ciphertext_and_tag


def decrypt_bytes(blob: bytes, password: str) -> bytes:
    _check_bytes(blob, MAX_FILE_BYTES + PACKAGE_OVERHEAD, "Encrypted data")
    if len(blob) <= PACKAGE_OVERHEAD or not blob.startswith(VERSION):
        raise DecryptionError()
    header = blob[:_HEADER_BYTES]
    salt = header[len(VERSION):]
    nonce = blob[_HEADER_BYTES:_PREFIX_BYTES]
    try:
        # The library authenticates the tag before returning any plaintext.
        return AESGCM(_derive_key(password, salt)).decrypt(nonce, blob[_PREFIX_BYTES:], header)
    except InvalidTag:
        raise DecryptionError() from None
