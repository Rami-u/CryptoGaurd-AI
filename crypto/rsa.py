"""Use RSA-OAEP to wrap keys and RSA-PSS to sign data.
Hybrid encryption lets AES-GCM handle messages larger than one RSA block.
"""
import os

from cryptography.exceptions import InvalidSignature, InvalidTag, UnsupportedAlgorithm
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from crypto.aes import KEY_BYTES, NONCE_BYTES, TAG_BYTES
from crypto.errors import DecryptionError, InvalidInputError, InvalidKeyError
from crypto.hashing import MAX_FILE_BYTES

# The fixed 2048-bit format makes the wrapped-key field a fixed size.
RSA_BITS = 2048
WRAPPED_KEY_BYTES = RSA_BITS // 8
# 65537 is the standard RSA public exponent.
PUBLIC_EXPONENT = 65537
# OAEP reserves two SHA-256 digests and two delimiter bytes.
DIRECT_MAX_BYTES = WRAPPED_KEY_BYTES - 2 * (hashes.SHA256().digest_size + 1)
# PSS uses a salt the size of its SHA-256 digest.
PSS_SALT_BYTES = hashes.SHA256().digest_size
# The version identifies this hybrid package format.
VERSION = b"\x01"
_HEADER_BYTES = len(VERSION) + WRAPPED_KEY_BYTES
_PREFIX_BYTES = _HEADER_BYTES + NONCE_BYTES
HYBRID_OVERHEAD = _PREFIX_BYTES + TAG_BYTES


def _oaep() -> padding.OAEP:
    # OAEP randomizes each RSA encryption and checks the padding on decryption.
    return padding.OAEP(padding.MGF1(hashes.SHA256()), hashes.SHA256(), None)


def _pss() -> padding.PSS:
    # PSS uses a random salt so signatures are not deterministic.
    return padding.PSS(padding.MGF1(hashes.SHA256()), salt_length=PSS_SALT_BYTES)


def _passphrase_bytes(passphrase: str | None) -> bytes | None:
    if passphrase is None:
        return None
    if not isinstance(passphrase, str) or not passphrase:
        raise ValueError
    return passphrase.encode("utf-8")


def _supported_key(key: rsa.RSAPublicKey) -> bool:
    return key.key_size == RSA_BITS and key.public_numbers().e == PUBLIC_EXPONENT


def _load_public(public_pem: bytes) -> rsa.RSAPublicKey:
    try:
        key = serialization.load_pem_public_key(public_pem)
    except (TypeError, ValueError, UnsupportedAlgorithm):
        raise InvalidKeyError() from None
    if not isinstance(key, rsa.RSAPublicKey) or not _supported_key(key):
        raise InvalidKeyError()
    return key


def _load_private(private_pem: bytes, passphrase: str | None) -> rsa.RSAPrivateKey:
    try:
        key = serialization.load_pem_private_key(private_pem, _passphrase_bytes(passphrase))
    except (TypeError, ValueError, UnsupportedAlgorithm):
        raise InvalidKeyError() from None
    if not isinstance(key, rsa.RSAPrivateKey) or not _supported_key(key.public_key()):
        raise InvalidKeyError()
    return key


def _check_data(data: bytes) -> None:
    if not isinstance(data, bytes) or not data:
        raise InvalidInputError("Data must be non-empty bytes")
    if len(data) > MAX_FILE_BYTES:
        raise InvalidInputError("Data must fit the 50 MB file limit")


def generate_keypair(bits: int = RSA_BITS, passphrase: str | None = None) -> tuple[bytes, bytes]:
    if type(bits) is not int or bits != RSA_BITS:
        raise InvalidInputError(f"RSA key size must be {RSA_BITS} bits")
    try:
        secret = _passphrase_bytes(passphrase)
        protection = serialization.BestAvailableEncryption(secret) if secret else serialization.NoEncryption()
    except ValueError:
        raise InvalidInputError("Passphrase must be non-empty UTF-8 text or omitted") from None

    key = rsa.generate_private_key(public_exponent=PUBLIC_EXPONENT, key_size=bits)
    try:
        private_pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, protection)
    except ValueError:
        raise InvalidInputError("Passphrase is too long for PEM export") from None
    public_pem = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return private_pem, public_pem


def hybrid_encrypt(data: bytes, public_pem: bytes) -> bytes:
    _check_data(data)
    public = _load_public(public_pem)
    session_key = os.urandom(KEY_BYTES)
    nonce = os.urandom(NONCE_BYTES)
    header = VERSION + public.encrypt(session_key, _oaep())
    # Bind the version and wrapped session key to the authenticated package.
    ciphertext_and_tag = AESGCM(session_key).encrypt(nonce, data, header)
    return header + nonce + ciphertext_and_tag


def hybrid_decrypt(blob: bytes, private_pem: bytes, passphrase: str | None = None) -> bytes:
    if not isinstance(blob, bytes):
        raise InvalidInputError("Encrypted data must be bytes")
    if len(blob) > MAX_FILE_BYTES + HYBRID_OVERHEAD:
        raise InvalidInputError("Encrypted data must fit the 50 MB file limit")
    if len(blob) <= HYBRID_OVERHEAD or not blob.startswith(VERSION):
        raise DecryptionError()
    private = _load_private(private_pem, passphrase)
    header, nonce = blob[:_HEADER_BYTES], blob[_HEADER_BYTES:_PREFIX_BYTES]
    try:
        session_key = private.decrypt(header[len(VERSION):], _oaep())
        if len(session_key) != KEY_BYTES:
            raise DecryptionError()
        return AESGCM(session_key).decrypt(nonce, blob[_PREFIX_BYTES:], header)
    except (ValueError, InvalidTag):
        raise DecryptionError() from None


def rsa_encrypt_direct(data: bytes, public_pem: bytes) -> bytes:
    _check_data(data)
    if len(data) > DIRECT_MAX_BYTES:
        raise InvalidInputError(f"Direct RSA input must be at most {DIRECT_MAX_BYTES} bytes")
    return _load_public(public_pem).encrypt(data, _oaep())


def rsa_decrypt_direct(blob: bytes, private_pem: bytes, passphrase: str | None = None) -> bytes:
    if not isinstance(blob, bytes) or not blob:
        raise InvalidInputError("Encrypted data must be non-empty bytes")
    if len(blob) != WRAPPED_KEY_BYTES:
        raise InvalidInputError(f"Direct RSA ciphertext must be {WRAPPED_KEY_BYTES} bytes")
    private = _load_private(private_pem, passphrase)
    try:
        return private.decrypt(blob, _oaep())
    except ValueError:
        raise DecryptionError() from None


def sign(data: bytes, private_pem: bytes, passphrase: str | None = None) -> bytes:
    _check_data(data)
    return _load_private(private_pem, passphrase).sign(data, _pss(), hashes.SHA256())


def verify(data: bytes, signature: bytes, public_pem: bytes) -> bool:
    if not isinstance(data, bytes) or len(data) > MAX_FILE_BYTES:
        raise InvalidInputError("Data must be bytes and fit the 50 MB file limit")
    if not isinstance(signature, bytes):
        raise InvalidInputError("Signature must be bytes")
    public = _load_public(public_pem)
    try:
        public.verify(signature, data, _pss(), hashes.SHA256())
        return True
    except InvalidSignature:
        return False
