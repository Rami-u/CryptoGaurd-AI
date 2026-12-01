"""Translate app actions into crypto and AI calls with safe status messages.
Keep file limits, text encoding and background work out of the GUI.
"""
import base64
import csv
from dataclasses import dataclass, field
from pathlib import Path
from queue import Queue
from tempfile import NamedTemporaryFile
from typing import Any, Callable

from ai import detector, password_model, recommender
from ai.model_loader import ModelUnavailableError, load_model
from crypto import aes, classical, hashing, rsa, toy_rsa
from crypto.errors import CryptoError, DecryptionError, InvalidInputError
from crypto.hashing import MAX_FILE_BYTES
from services.background import start_worker

# Encrypted files need space for the format header and authentication tag.
_MAX_OVERHEAD = max(aes.PACKAGE_OVERHEAD, rsa.HYBRID_OVERHEAD)
_AI_DISABLED = "AI features disabled: the password strength model is unavailable."
_BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "docs" / "benchmarks.csv"


@dataclass(frozen=True)
class Result:
    status: str
    message: str
    data: Any = field(default=None, repr=False)


def _guard(work: Callable[[], Result]) -> Result:
    try:
        return work()
    except CryptoError as error:
        return Result("error", str(error))
    except Exception:
        # Internal exceptions can contain user input. Display only a safe message.
        return Result("error", "The operation could not be completed.")


def _perform(work: Callable[[], Any], message: str) -> Result:
    return _guard(lambda: Result("ok", message, work()))


def submit(work: Callable[[], Result], results: Queue[Result]) -> None:
    try:
        start_worker(lambda: _guard(work), results)
    except RuntimeError:
        results.put(Result("error", "Could not start background work."))


def initialize_models() -> Result:
    def initialize() -> Result:
        unavailable = []
        for filename, label in (
            (password_model.MODEL_NAME, "password strength"),
            (detector.MODEL_NAME, "sensitive-data detection"),
        ):
            try:
                load_model(filename)
            except ModelUnavailableError:
                unavailable.append(label)
        if unavailable:
            return Result("warning", "AI features disabled: " + ", ".join(unavailable) + ".")
        return Result("ok", "Password strength and sensitive-data models are ready.")

    return _guard(initialize)


def analyze(text: str) -> Result:
    return _perform(lambda: detector.analyze(text), "Scan complete.")


def recommend(report: detector.RiskReport, intent: str, goal: str | None = None) -> Result:
    return _perform(lambda: recommender.recommend(report, intent, goal), "Recommendation ready.")


def assess_password(password: str, high_risk: bool = False) -> Result:
    def assess() -> Result:
        try:
            strength = password_model.assess(password)
        except ModelUnavailableError:
            return Result("warning", _AI_DISABLED)
        if strength.label == "weak":
            return Result("warning", "Weak password. Use a Strong password or confirm your choice.", strength)
        if strength.label == "medium" and high_risk:
            return Result("warning", "Medium password for high-risk data. Choose a Strong password.", strength)
        return Result("ok", f"{strength.label.title()} password.", strength)

    return _guard(assess)


def _text_bytes(text: str, field_name: str, *, allow_empty: bool = False) -> bytes:
    if not isinstance(text, str) or (not text and not allow_empty):
        raise InvalidInputError(f"Enter {field_name.lower()} first")
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:
        raise InvalidInputError(f"{field_name} must be valid UTF-8 text") from None


def _file_path(path: str) -> Path:
    if not isinstance(path, str) or not path:
        raise InvalidInputError("Choose a file first")
    return Path(path)


def _read_binary(path: str, limit: int) -> bytes:
    try:
        with _file_path(path).open("rb") as file:
            data = file.read(limit + 1)
    except (OSError, ValueError):
        raise InvalidInputError("Choose a readable file") from None
    if len(data) > limit:
        raise InvalidInputError("File must fit the 50 MB limit")
    return data


def _text_file_limit(encrypted: bool) -> int:
    if encrypted:
        return 4 * ((MAX_FILE_BYTES + _MAX_OVERHEAD + 2) // 3)
    return MAX_FILE_BYTES


def load_text(path: str, encrypted: bool = False) -> Result:
    def read() -> str:
        try:
            return _read_binary(path, _text_file_limit(encrypted)).decode("utf-8")
        except UnicodeDecodeError:
            raise InvalidInputError("Choose a UTF-8 text file") from None

    return _perform(read, "File loaded.")


def save_output(path: str, data: str | bytes, encrypted: bool = False) -> Result:
    def save() -> None:
        destination = _file_path(path)
        if isinstance(data, str):
            payload, limit = _text_bytes(data, "Output", allow_empty=True), _text_file_limit(encrypted)
        elif isinstance(data, bytes):
            payload = data
            limit = MAX_FILE_BYTES + (_MAX_OVERHEAD if encrypted else 0)
        else:
            raise InvalidInputError("Output must be text or bytes")
        if len(payload) > limit:
            raise InvalidInputError("File must fit the 50 MB limit")
        staged = None
        try:
            with NamedTemporaryFile(dir=destination.parent, delete=False) as file:
                staged = Path(file.name)
                file.write(payload)
            # Replace the destination only after writing the complete output.
            staged.replace(destination)
        except (OSError, ValueError):
            raise InvalidInputError("Could not save to the chosen path") from None
        finally:
            if staged is not None:
                staged.unlink(missing_ok=True)

    return _perform(save, "File saved.")


def _message_bytes(text: str, path: str | None) -> bytes:
    data = _text_bytes(text, "Text", allow_empty=True) if path is None else _read_binary(path, MAX_FILE_BYTES)
    if len(data) > MAX_FILE_BYTES:
        raise InvalidInputError("Data must fit the 50 MB file limit")
    return data


def _decode_package(token: str) -> bytes:
    if not isinstance(token, str) or not token.strip():
        raise InvalidInputError("Enter encrypted text first")
    if len(token) > _text_file_limit(True):
        raise InvalidInputError("Encrypted text must fit the 50 MB file limit")
    try:
        return base64.b64decode(token.strip(), validate=True)
    except ValueError:
        raise DecryptionError() from None


def _shift(key: str) -> int:
    try:
        return int(key, 10)
    except (TypeError, ValueError):
        raise InvalidInputError(f"Shift must be a number from 1 to {classical.MAX_SHIFT}") from None


def transform_classical(text: str, algorithm: str, key: str, decrypt: bool = False) -> Result:
    def transform() -> str:
        if algorithm == "Caesar":
            operation = classical.caesar_decrypt if decrypt else classical.caesar_encrypt
            return operation(text, _shift(key))
        if algorithm == "Vigenere":
            operation = classical.vigenere_decrypt if decrypt else classical.vigenere_encrypt
            return operation(text, key)
        raise InvalidInputError("Choose Caesar or Vigenere")

    return _perform(transform, "Classical cipher complete.")


def trace_classical(text: str, algorithm: str, key: str, decrypt: bool = False) -> Result:
    def trace() -> classical.ClassicalTrace:
        if algorithm == "Caesar":
            return classical.trace_caesar(text, _shift(key), decrypt)
        if algorithm == "Vigenere":
            return classical.trace_vigenere(text, key, decrypt)
        raise InvalidInputError("Choose Caesar or Vigenere")

    return _perform(trace, "Classical cipher complete.")


def break_caesar(text: str) -> Result:
    return _perform(lambda: classical.caesar_break(text), "Ranked all Caesar shifts.")


def encrypt_aes(text: str, password: str, path: str | None = None) -> Result:
    def encrypt() -> str | bytes:
        if path is None:
            return aes.encrypt_text(text, password)
        return aes.encrypt_bytes(_read_binary(path, MAX_FILE_BYTES), password)

    return _perform(encrypt, "AES encryption complete.")


def decrypt_aes(token: str, password: str, path: str | None = None) -> Result:
    def decrypt() -> str | bytes:
        if path is None:
            return aes.decrypt_text(token.strip() if isinstance(token, str) else token, password)
        return aes.decrypt_bytes(_read_binary(path, MAX_FILE_BYTES + aes.PACKAGE_OVERHEAD), password)

    return _perform(decrypt, "AES decryption complete.")


def generate_rsa(passphrase: str | None = None) -> Result:
    def generate() -> tuple[str, str]:
        private, public = rsa.generate_keypair(passphrase=passphrase)
        return private.decode("ascii"), public.decode("ascii")

    return _perform(generate, "RSA keys generated.")


def learn_rsa_math() -> Result:
    return _perform(toy_rsa.explain, "Textbook RSA example.")


def encrypt_rsa(text: str, public_key: str, path: str | None = None, direct: bool = False) -> Result:
    def encrypt() -> str | bytes:
        operation = rsa.rsa_encrypt_direct if direct else rsa.hybrid_encrypt
        blob = operation(_message_bytes(text, path), _text_bytes(public_key, "Public key"))
        return base64.b64encode(blob).decode("ascii") if path is None else blob

    return _perform(encrypt, "RSA encryption complete.")


def decrypt_rsa(
    token: str, private_key: str, passphrase: str | None = None, path: str | None = None, direct: bool = False,
) -> Result:
    def decrypt() -> str | bytes:
        operation = rsa.rsa_decrypt_direct if direct else rsa.hybrid_decrypt
        blob = _decode_package(token) if path is None else _read_binary(path, MAX_FILE_BYTES + rsa.HYBRID_OVERHEAD)
        data = operation(blob, _text_bytes(private_key, "Private key"), passphrase)
        if path is not None:
            return data
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            raise InvalidInputError("Decrypted data is not valid UTF-8 text; use File mode for binary data.") from None

    return _perform(decrypt, "RSA decryption complete.")


def compute_integrity(
    mode: str, text: str, key: str = "", path: str | None = None, passphrase: str | None = None,
) -> Result:
    def compute() -> str:
        if mode == "sha-256":
            return hashing.sha256_hex(_message_bytes(text, None)) if path is None else hashing.sha256_file(path)
        data = _message_bytes(text, path)
        if mode == "hmac-sha256":
            return hashing.hmac_sha256_hex(data, _text_bytes(key, "HMAC secret"))
        if mode == "rsa-pss":
            signature = rsa.sign(data, _text_bytes(key, "Private key"), passphrase)
            return base64.b64encode(signature).decode("ascii")
        raise InvalidInputError("Choose SHA-256, HMAC or Signature")

    return _perform(compute, "Integrity value created.")


def verify_integrity(
    mode: str, text: str, expected: str, key: str = "", path: str | None = None,
) -> Result:
    def verify() -> Result:
        if mode == "sha-256" and path is not None:
            matches = hashing.verify_sha256_file(path, expected)
        else:
            data = _message_bytes(text, path)
            if mode == "sha-256":
                matches = hashing.verify_sha256(data, expected)
            elif mode == "hmac-sha256":
                matches = hashing.hmac_verify(data, _text_bytes(key, "HMAC secret"), expected)
            elif mode == "rsa-pss":
                try:
                    signature = base64.b64decode(expected.strip(), validate=True)
                except (AttributeError, ValueError):
                    raise InvalidInputError("Expected signature must be Base64 text") from None
                matches = rsa.verify(data, signature, _text_bytes(key, "Public key"))
            else:
                raise InvalidInputError("Choose SHA-256, HMAC or Signature")
        if matches:
            return Result("ok", "Integrity check passed.", True)
        return Result("error", "Integrity check did not match.", False)

    return _guard(verify)


def desktop_limits() -> dict[str, int]:
    """Send the engine's parameter limits to the desktop controls."""
    return {
        "caesar_shift": classical.MAX_SHIFT,
        "rsa_bits": rsa.RSA_BITS,
        "direct_bytes": rsa.DIRECT_MAX_BYTES,
        "pbkdf2_iterations": aes.PBKDF2_ITERATIONS,
    }


def encryption_details(value: bytes | str, algorithm: str, decrypt: bool, direct: bool = False) -> dict[str, Any]:
    """Describe the package associated with a successful encryption or decryption."""
    if isinstance(value, bytes):
        size = len(value)
    elif decrypt:
        size = len(value.encode("utf-8"))
    else:
        # Count the bytes in our Base64 output without copying or decoding the ciphertext.
        padding = int(value.endswith("=")) + int(value.endswith("=="))
        size = len(value) // 4 * 3 - padding
    if direct:
        fields = [("OAEP ciphertext", rsa.WRAPPED_KEY_BYTES if decrypt else size)]
        name = "RSA-OAEP"
    else:
        password_based = algorithm == "aes"
        version, header = (aes.VERSION, ("Salt", aes.SALT_BYTES)) if password_based else (
            rsa.VERSION, ("Wrapped AES key", rsa.WRAPPED_KEY_BYTES)
        )
        overhead = aes.PACKAGE_OVERHEAD if password_based else rsa.HYBRID_OVERHEAD
        fields = [
            (f"Version {version[0]}", len(version)), header, ("Nonce", aes.NONCE_BYTES),
            ("Ciphertext", size if decrypt else size - overhead), ("Authentication tag", aes.TAG_BYTES),
        ]
        name = "AES-256-GCM" if password_based else "RSA-OAEP + AES-GCM"
    return {"name": name, "fields": [{"label": label, "bytes": length} for label, length in fields]}


def read_benchmarks() -> Result:
    """Read the recorded T29 measurements used by the desktop comparison."""
    def read() -> list[dict[str, Any]]:
        with _BENCHMARK_PATH.open(encoding="utf-8", newline="") as file:
            return [
                {**row, "median_ms": float(row["median_ms"]) if row["median_ms"] else None, "trials": int(row["trials"])}
                for row in csv.DictReader(file)
            ]

    return _perform(read, "Recorded benchmarks loaded.")
