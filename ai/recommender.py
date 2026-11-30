"""Suggest an algorithm from the risk level and intended use.
Use the same tab names that users see in the desktop interface.
"""
from dataclasses import dataclass

from ai.detector import RISK_LEVELS, RiskReport
from crypto.errors import InvalidInputError

_LEVEL_RANK = {level: rank for rank, level in enumerate(RISK_LEVELS)}
_VERIFY = {
    "accidental": ("sha-256", "A fingerprint reveals accidental corruption or a bad download."),
    "tampering": ("hmac-sha256", "A shared secret is needed to recompute the message tag."),
    "author": ("rsa-pss", "Only the private-key owner can sign. Anyone with the public key can verify."),
}


@dataclass
class Recommendation:
    algorithm: str
    tab: str
    rationale: str
    warnings: list[str]


def _context_warnings(report: RiskReport, intent: str) -> list[str]:
    warnings: list[str] = []
    if report.findings:
        kinds = ", ".join(dict.fromkeys(finding.kind.replace("_", " ") for finding in report.findings))
        warnings.append(f"Detected sensitive categories: {kinds}.")
    if (
        report.ml_level in _LEVEL_RANK
        and _LEVEL_RANK[report.ml_level] > _LEVEL_RANK[report.level]
    ):
        warnings.append(
            f"Classifier noted possible {report.ml_level}-risk context below the confidence threshold; review before sharing."
        )
    if intent == "verify" and report.level in ("medium", "high"):
        warnings.append(
            "Verification checks integrity or authorship only; it does not encrypt sensitive data."
        )
    return warnings


def recommend(report: RiskReport, intent: str, goal: str | None = None) -> Recommendation:
    if not isinstance(report, RiskReport) or report.level not in ("low", "medium", "high"):
        raise InvalidInputError("Risk level must be Low, Medium or High")
    if intent not in ("store", "send", "verify"):
        raise InvalidInputError("Intent must be Store, Send or Verify")
    if intent == "verify":
        if not isinstance(goal, str) or goal not in _VERIFY:
            raise InvalidInputError("Verify goal must be accidental change, tampering or author")
        algorithm, reason = _VERIFY[goal]
        return Recommendation(algorithm, "Hash / Sign", reason, _context_warnings(report, intent))
    if goal is not None:
        raise InvalidInputError("A goal is only used with Verify")

    warnings = _context_warnings(report, intent)
    if report.level == "high":
        warnings.append("Choose a Strong password for high-risk data. A Medium password deserves extra caution.")
    if intent == "store":
        if report.level == "low":
            return Recommendation("aes-256-gcm", "AES", "Nothing sensitive was found. Encryption is optional.", warnings)
        return Recommendation(
            "aes-256-gcm", "AES", "One password is enough when you store your own data. GCM detects tampering.", warnings,
        )
    if report.level == "low":
        return Recommendation("none", "Smart Scan", "Nothing sensitive was found. Encryption is optional.", warnings)
    warnings.append("If you use AES instead, share the password over a separate channel.")
    return Recommendation(
        "rsa-hybrid", "RSA",
        "Only the recipient's private key decrypts. You can send it without sharing a secret in advance.",
        warnings,
    )
