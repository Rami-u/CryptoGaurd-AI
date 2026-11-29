"""Find structured sensitive data with local rules.
Return text spans and generic messages so reports never contain secret values.
"""
import re
from collections import deque
from dataclasses import dataclass
from datetime import date

from crypto.errors import InvalidInputError

# Egyptian users often type either Arabic digit set. Each maps to one character.
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)
_GOVERNORATE_CODES = frozenset(
    "01 02 03 04 11 12 13 14 15 16 17 18 19 21 22 23 24 25 26 27 28 29 31 32 33 34 35 88".split()
)
_LEVELS = {"low": 0, "medium": 1, "high": 2}
# The card rule accepts payment card lengths before calculating Luhn.
_CARD_MIN_DIGITS = 13
_CARD_MAX_DIGITS = 19
_DIGIT_GROUP = re.compile(r"[0-9]+")
_CARD_RUN = re.compile(r"[0-9]+(?:[ -]+[0-9]+)*")
# A low-confidence model result should not affect the risk decision.
ML_CONFIDENCE_THRESHOLD = 0.6


@dataclass
class Finding:
    kind: str
    start: int
    end: int
    severity: str
    message: str


@dataclass
class RiskReport:
    level: str
    findings: list[Finding]
    ml_level: str | None
    ml_probabilities: dict[str, float]
    reasons: list[str]


def _valid_card(digits: str) -> bool:
    if not _CARD_MIN_DIGITS <= len(digits) <= _CARD_MAX_DIGITS:
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        digit = int(char)
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def _longest_card_span(run: re.Match[str]) -> tuple[int, int] | None:
    recent = deque()
    digit_count = 0
    longest = 0
    span = None
    for group in _DIGIT_GROUP.finditer(run.string, run.start(), run.end()):
        digits = group.group()
        if len(digits) > _CARD_MAX_DIGITS:
            recent.clear()
            digit_count = 0
            continue
        # Only groups that can still fit in a card belong in the window.
        recent.append((group.start(), digits))
        digit_count += len(digits)
        while digit_count > _CARD_MAX_DIGITS:
            digit_count -= len(recent.popleft()[1])

        candidate = ""
        for start, prefix in reversed(recent):
            candidate = prefix + candidate
            if len(candidate) > longest and _valid_card(candidate):
                longest = len(candidate)
                span = start, group.end()
    return span


def _valid_national_id(candidate: str) -> bool:
    if candidate[7:9] not in _GOVERNORATE_CODES:
        return False
    century = 1900 if candidate[0] == "2" else 2000
    try:
        date(century + int(candidate[1:3]), int(candidate[3:5]), int(candidate[5:7]))
    except ValueError:
        return False
    return True


_RULES = (
    ("national_id", "high", "Egyptian national ID",
     re.compile(r"(?<![0-9])[23][0-9]{13}(?![0-9])"), _valid_national_id),
    ("password", "high", "Password disclosure",
     re.compile(r"""\b(?:password|pwd|passcode)\s*[:=][ \t]*(?=\S)(?:"[^"\r\n]+"|'[^'\r\n]+'|[^\s;]+)""", re.I), None),
    ("private_key", "high", "PEM private key header",
     re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"), None),
    ("api_key", "high", "AWS access key ID pattern",
     re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), None),
    ("email", "medium", "Email address",
     re.compile(r"(?<![\w.%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![\w-])"), None),
    ("phone", "medium", "Egyptian mobile number",
     re.compile(r"(?<![0-9])(?:\+20 ?|0)1[0125][0-9]{8}(?![0-9])"), None),
)


def _fuse_levels(rule_level: str, probabilities: dict[str, float]) -> str:
    if not probabilities:
        return rule_level
    ml_level = max(probabilities, key=probabilities.__getitem__)
    if probabilities[ml_level] < ML_CONFIDENCE_THRESHOLD:
        return rule_level
    return max(rule_level, ml_level, key=_LEVELS.__getitem__)


def analyze(text: str) -> RiskReport:
    if not isinstance(text, str) or not text.strip():
        raise InvalidInputError("Text to analyze must be non-empty")
    normalized = text.translate(_ARABIC_DIGITS)
    findings = []
    for run in _CARD_RUN.finditer(normalized):
        span = _longest_card_span(run)
        if span is not None:
            findings.append(Finding("credit_card", *span, "high", "Valid credit card number"))
    for kind, severity, message, pattern, check in _RULES:
        for match in pattern.finditer(normalized):
            if check is None or check(match.group()):
                findings.append(Finding(kind, match.start(), match.end(), severity, message))
    findings.sort(key=lambda finding: (finding.start, finding.end))
    rule_level = max((finding.severity for finding in findings), key=_LEVELS.__getitem__, default="low")
    reasons = list(dict.fromkeys(finding.message for finding in findings))
    return RiskReport(_fuse_levels(rule_level, {}), findings, None, {}, reasons or ["No sensitive patterns found"])
