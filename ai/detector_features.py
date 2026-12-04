"""Extract compact contextual text features for the sensitive-data classifier.
Kept inside ai/ so verified joblib artifacts load at runtime without importing training/.
"""
import re

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
_DIGIT_RUN = re.compile(r"\d{3,}")
_ID_TOKEN = re.compile(r"\b[A-Z]{2,}[_-][A-Z0-9_-]{2,}\b")
_TITLE_PAIR = re.compile(r"\b[A-Z][a-z]{1,15}\s+[A-Z][a-z]{1,15}\b")
_ADDR_CUES = re.compile(
    r"\b(?:street|st|road|rd|avenue|ave|boulevard|blvd|lane|ln|court|ct|suite|apt|floor|unit)\b", re.I,
)
_CRED_CUES = re.compile(
    r"\b(?:pin|password|passphrase|secret|code|account|acct|employee|staff|personnel|iban|swift|ssn)\b", re.I,
)
_PHONE_SHAPE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")


def contextual_features(texts: list[str]) -> list[list[float]]:
    """Return 9 numeric contextual cues for each text snippet."""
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
