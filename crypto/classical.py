"""Implement Caesar and Vigenere to teach letter shifts.
Only ASCII letters are shifted, so punctuation and other scripts stay intact.
"""
from dataclasses import dataclass
from string import ascii_letters, ascii_lowercase, ascii_uppercase

from crypto.errors import InvalidInputError

# Caesar can use every nonzero shift in the English alphabet.
MAX_SHIFT = len(ascii_lowercase) - 1
# Keep animation payloads small even when the full cipher handles a file-sized input.
TRACE_LIMIT = 128
# Approximate English letter percentages, in alphabet order, for ranking.
ENGLISH_PERCENTAGES = (
    8.17, 1.49, 2.78, 4.25, 12.70, 2.23, 2.02, 6.09, 6.97, 0.15, 0.77,
    4.03, 2.41, 6.75, 7.51, 1.93, 0.10, 5.99, 6.33, 9.06, 2.76, 0.98,
    2.36, 0.15, 1.97, 0.07,
)


@dataclass(frozen=True, repr=False)
class LetterStep:
    source: str
    target: str
    shift: int | None
    key_letter: str | None = None


@dataclass(frozen=True, repr=False)
class ClassicalTrace:
    output: str
    steps: list[LetterStep]
    alphabet: str
    rows: list[str]
    character_count: int


def _check_text(text: str) -> None:
    if not isinstance(text, str) or not text:
        raise InvalidInputError("Text must be a non-empty string")


def _check_shift(shift: int) -> None:
    if type(shift) is not int or not 1 <= shift <= MAX_SHIFT:
        raise InvalidInputError(f"Shift must be an integer from 1 to {MAX_SHIFT}")


def _rotate(letter: str, shift: int) -> str:
    base = ord("A") if letter.isupper() else ord("a")
    return chr(base + (ord(letter) - base + shift) % len(ascii_lowercase))


def _shift_text(text: str, shift: int) -> str:
    return "".join(_rotate(c, shift) if c in ascii_letters else c for c in text)


def caesar_encrypt(text: str, shift: int) -> str:
    _check_text(text)
    _check_shift(shift)
    return _shift_text(text, shift)


def caesar_decrypt(text: str, shift: int) -> str:
    _check_text(text)
    _check_shift(shift)
    return _shift_text(text, -shift)


def _english_score(text: str) -> float:
    counts = [0] * len(ascii_lowercase)
    for letter in text:
        if letter in ascii_letters:
            counts[ord(letter.lower()) - ord("a")] += 1
    total = sum(counts)
    if total == 0:
        return 0.0
    # Chi-square compares observed and expected counts. Smaller is closer.
    distance = 0.0
    for count, percent in zip(counts, ENGLISH_PERCENTAGES):
        expected = total * percent / 100
        distance += (count - expected) ** 2 / expected
    return 1 / (1 + distance)


def caesar_break(ciphertext: str) -> list[tuple[int, str, float]]:
    _check_text(ciphertext)
    # Caesar has only 25 keys, so checking every key is easy.
    candidates = []
    for shift in range(1, MAX_SHIFT + 1):
        plaintext = _shift_text(ciphertext, -shift)
        candidates.append((shift, plaintext, _english_score(plaintext)))
    return sorted(candidates, key=lambda candidate: candidate[2], reverse=True)


def _vigenere(text: str, key: str, direction: int, steps: list[LetterStep] | None = None) -> str:
    _check_text(text)
    if not isinstance(key, str) or not key or any(c not in ascii_letters for c in key):
        raise InvalidInputError("Vigenere key must contain only letters A-Z")
    # A repeating key lets an analyst guess its length and study each column.
    shifts = [ord(letter.lower()) - ord("a") for letter in key]
    result = []
    position = 0
    for source in text:
        letter, shift, key_index = source, None, None
        if source in ascii_letters:
            key_index = position % len(shifts)
            shift = direction * shifts[key_index]
            letter = _rotate(source, shift)
            position += 1
        result.append(letter)
        if steps is not None and len(steps) < TRACE_LIMIT:
            key_letter = key[key_index].upper() if key_index is not None else None
            steps.append(LetterStep(source, letter, shift, key_letter))
    return "".join(result)


def vigenere_encrypt(text: str, key: str) -> str:
    return _vigenere(text, key, 1)


def vigenere_decrypt(text: str, key: str) -> str:
    return _vigenere(text, key, -1)


def trace_caesar(text: str, shift: int, decrypt: bool) -> ClassicalTrace:
    """Pair a preview of the real output with the selected alphabet mapping."""
    operation = caesar_decrypt if decrypt else caesar_encrypt
    output = operation(text, shift)
    applied_shift = -shift if decrypt else shift
    steps = [
        LetterStep(source, target, applied_shift if source in ascii_letters else None)
        for source, target in zip(text[:TRACE_LIMIT], output[:TRACE_LIMIT])
    ]
    return ClassicalTrace(output, steps, ascii_uppercase, [_shift_text(ascii_uppercase, applied_shift)], len(text))


def trace_vigenere(text: str, key: str, decrypt: bool) -> ClassicalTrace:
    """Record the key position used by the same loop that produces the result."""
    steps: list[LetterStep] = []
    output = _vigenere(text, key, -1 if decrypt else 1, steps)
    # A standard Vigenere square shows forward shifts. Decryption reads along a row in reverse.
    rows = [_shift_text(ascii_uppercase, shift) for shift in range(len(ascii_uppercase))]
    return ClassicalTrace(output, steps, ascii_uppercase, rows, len(text))
