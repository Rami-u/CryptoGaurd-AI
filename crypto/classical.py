"""Implement Caesar and Vigenere to teach letter shifts.
Only ASCII letters are shifted, so punctuation and other scripts stay intact.
"""
from string import ascii_letters, ascii_lowercase

from crypto.errors import InvalidInputError

# Caesar can use every nonzero shift in the English alphabet.
MAX_SHIFT = len(ascii_lowercase) - 1
# Approximate English letter percentages, in alphabet order, for ranking.
ENGLISH_PERCENTAGES = (
    8.17, 1.49, 2.78, 4.25, 12.70, 2.23, 2.02, 6.09, 6.97, 0.15, 0.77,
    4.03, 2.41, 6.75, 7.51, 1.93, 0.10, 5.99, 6.33, 9.06, 2.76, 0.98,
    2.36, 0.15, 1.97, 0.07,
)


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


def _vigenere(text: str, key: str, direction: int) -> str:
    _check_text(text)
    if not isinstance(key, str) or not key or any(c not in ascii_letters for c in key):
        raise InvalidInputError("Vigenere key must contain only letters A-Z")
    # A repeating key lets an analyst guess its length and study each column.
    shifts = [ord(letter.lower()) - ord("a") for letter in key]
    result = []
    position = 0
    for letter in text:
        if letter in ascii_letters:
            letter = _rotate(letter, direction * shifts[position % len(shifts)])
            position += 1
        result.append(letter)
    return "".join(result)


def vigenere_encrypt(text: str, key: str) -> str:
    return _vigenere(text, key, 1)


def vigenere_decrypt(text: str, key: str) -> str:
    return _vigenere(text, key, -1)
