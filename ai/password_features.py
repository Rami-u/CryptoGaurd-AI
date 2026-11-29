"""Extract password features without storing input.
Training and inference use the same numeric features alongside character n-grams.
"""
import re
from collections import Counter
from functools import lru_cache
from math import log2
from pathlib import Path

_COMMON_PATH = Path(__file__).resolve().parents[1] / "docs" / "COMMON_PASSWORDS.txt"
_SEQUENCES = ("abcdefghijklmnopqrstuvwxyz", "0123456789", "qwertyuiop", "asdfghjkl", "zxcvbnm")
_REPEAT = re.compile(r"(.{1,4})\1{2}")


@lru_cache(maxsize=1)
def common_examples() -> frozenset[str]:
    lines = _COMMON_PATH.read_text(encoding="utf-8").splitlines()
    return frozenset(line.casefold() for line in lines if line and not line.startswith("#"))


def _entropy(password: str) -> float:
    if not password:
        return 0.0
    fractions = (count / len(password) for count in Counter(password).values())
    return -sum(fraction * log2(fraction) for fraction in fractions)


def _has_sequence(password: str) -> bool:
    lower = password.lower()
    for index in range(len(lower) - 2):
        triple = lower[index:index + 3]
        if any(triple in sequence or triple[::-1] in sequence for sequence in _SEQUENCES):
            return True
    return False


def characteristics(passwords: list[str]) -> list[list[float]]:
    common = common_examples()
    features = []
    for password in passwords:
        counts = [
            sum(char.islower() for char in password),
            sum(char.isupper() for char in password),
            sum(char.isdigit() for char in password),
            sum(not char.isalnum() for char in password),
        ]
        features.append([
            len(password), *counts, sum(count > 0 for count in counts), _entropy(password),
            int(password.casefold() in common), int(bool(_REPEAT.search(password))),
            int(_has_sequence(password)),
        ])
    return features
