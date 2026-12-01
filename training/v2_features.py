"""Shared importable feature transformers for isolated V2 ML experiments.
Kept in a dedicated module so joblib artifacts never bind to __main__.
"""
import re

from ai.password_features import characteristics

_TOKENS = re.compile(r"[A-Za-z]+|\d+")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
_DIGIT_RUN = re.compile(r"\d{3,}")
_ID_TOKEN = re.compile(r"\b[A-Z]{2,}[_-][A-Z0-9_-]{2,}\b")
_TITLE_PAIR = re.compile(r"\b[A-Z][a-z]{1,15}\s+[A-Z][a-z]{1,15}\b")
_ADDR_CUES = re.compile(r"\b(?:street|st|road|rd|avenue|ave|boulevard|blvd|lane|ln|court|ct|suite|apt|floor|unit)\b", re.I)
_CRED_CUES = re.compile(r"\b(?:pin|password|passphrase|secret|code|account|acct|employee|staff|personnel|iban|swift|ssn)\b", re.I)
_PHONE_SHAPE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")


def _char_class(ch: str) -> int:
    if ch.islower():
        return 0
    if ch.isupper():
        return 1
    if ch.isdigit():
        return 2
    return 3


def extended_characteristics(passwords: list[str]) -> list[list[float]]:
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


def contextual_features(texts: list[str]) -> list[list[float]]:
    feats = []
    for raw in texts:
        text = raw.translate(_ARABIC_DIGITS)
        digits = sum(c.isdigit() for c in text)
        feats.append([
            len(text) / 100.0,
            float(digits),
            float(len(_DIGIT_RUN.findall(text))),
            float(len(_ID_TOKEN.findall(text))),
            float(len(_TITLE_PAIR.findall(text))),
            float(len(_ADDR_CUES.findall(text))),
            float(len(_CRED_CUES.findall(text))),
            float(len(_PHONE_SHAPE.findall(text))),
            float("@" in text and "." in text),
        ])
    return feats
