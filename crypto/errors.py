"""Define errors the controller can safely show to users.
Use one decryption message for authentication and package failures.
"""


class CryptoError(Exception):
    """Base class for errors the application can display."""


class InvalidInputError(CryptoError):
    """An input does not follow the rule for its field."""


class InvalidKeyError(CryptoError):
    """A key could not be read or has the wrong type."""

    def __init__(self) -> None:
        super().__init__("Invalid key")


class DecryptionError(CryptoError):
    """Decryption failed before any plaintext could be returned."""

    def __init__(self) -> None:
        super().__init__("Decryption failed: wrong key or the data was modified")
