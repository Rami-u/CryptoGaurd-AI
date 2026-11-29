"""Score a password locally with a verified model and weak-password rules.
Return generic hints and probabilities without keeping the password.
"""
from dataclasses import dataclass

from ai.model_loader import ModelUnavailableError, load_model
from ai.password_features import is_common_password
from crypto.errors import InvalidInputError

MODEL_NAME = "password_model.joblib"
# The specification always rates shorter passwords Weak.
MIN_LENGTH = 8


@dataclass
class StrengthResult:
    label: str
    score: float
    hints: list[str]


def weak_password_hint(password: str) -> str | None:
    if len(password) < MIN_LENGTH:
        return f"Use at least {MIN_LENGTH} characters."
    if is_common_password(password):
        return "Choose a password that avoids common words and predictable substitutions."
    return None


def assess(password: str) -> StrengthResult:
    if not isinstance(password, str):
        raise InvalidInputError("Password must be text")
    hint = weak_password_hint(password)
    if hint is not None:
        return StrengthResult("weak", 1.0, [hint])
    model = load_model(MODEL_NAME)
    try:
        probabilities = model.predict_proba([password])[0]
        best = max(range(len(probabilities)), key=probabilities.__getitem__)
        label, score = str(model.classes_[best]), float(probabilities[best])
    except (AttributeError, ValueError, TypeError, OSError, IndexError):
        raise ModelUnavailableError("Password strength assessment is unavailable.") from None
    hints = {
        "weak": ["Use a longer passphrase with unrelated words."],
        "medium": ["Add another unrelated word or use a longer generated password."],
        "strong": [],
    }
    if label not in hints:
        raise ModelUnavailableError("Password strength assessment is unavailable.")
    return StrengthResult(label, score, hints[label])
