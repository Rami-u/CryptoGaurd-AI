"""Extract password features without storing input.
Training and inference use the same numeric features alongside character n-grams.
"""
import re
from collections import Counter
from functools import lru_cache
from math import log2
from pathlib import Path

_COMMON_PATH = Path(__file__).resolve().parents[1] / "data" / "common_passwords.txt"
_LEET = str.maketrans("@013$57", "aolesst")
_SEQUENCES = ("abcdefghijklmnopqrstuvwxyz", "0123456789", "qwertyuiop", "asdfghjkl", "zxcvbnm")
_REPEAT = re.compile(r"(.{1,4})\1{2}")
_TOKENS = re.compile(r"[A-Za-z]+|\d+")


@lru_cache(maxsize=1)
def common_examples() -> frozenset[str]:
    lines = _COMMON_PATH.read_text(encoding="utf-8").splitlines()
    return frozenset(line.casefold() for line in lines if line and not line.startswith("#"))


def _trim_suffix(value: str) -> str:
    end = len(value)
    while end and not value[end - 1].isalpha():
        end -= 1
    return value[:end]


def _lookup_forms(password: str) -> tuple[str, str, str]:
    folded = password.casefold()
    translated = folded.translate(_LEET)
    # A trailing digit can represent a letter or belong to an added suffix.
    return folded, _trim_suffix(translated), _trim_suffix(folded).translate(_LEET)


@lru_cache(maxsize=1)
def _common_forms() -> frozenset[str]:
    return frozenset(form for example in common_examples() for form in _lookup_forms(example) if form)


def is_common_password(password: str) -> bool:
    common = _common_forms()
    return any(form in common for form in _lookup_forms(password))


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
            int(is_common_password(password)), int(bool(_REPEAT.search(password))),
            int(_has_sequence(password)),
        ])
    return features


def _char_class(ch: str) -> int:
    if ch.islower():
        return 0
    if ch.isupper():
        return 1
    if ch.isdigit():
        return 2
    return 3


def extended_characteristics(passwords: list[str]) -> list[list[float]]:
    """Return 16 structural password features without storing input."""
    base = characteristics(passwords)
    out = []
    for pw, row in zip(passwords, base):
        n = max(len(pw), 1)
        classes = [_char_class(c) for c in pw]
        transitions = sum(1 for a, b in zip(classes, classes[1:]) if a != b)
        max_run = 0
        cur_run = 0
        prev = -1
        for cl in classes:
            cur_run = cur_run + 1 if cl == prev else 1
            prev = cl
            if cur_run > max_run:
                max_run = cur_run
        tokens = len(_TOKENS.findall(pw))
        alpha = row[1] + row[2]
        out.append([
            *row,
            float(tokens),
            float(transitions),
            float(max_run),
            alpha / n,
            row[3] / n,
            row[4] / n,
        ])
    return out
