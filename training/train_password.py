"""Train and evaluate a local password classifier.
Keep examples in memory and publish only the selected model and aggregate metrics.
"""
import csv
import json
from pathlib import Path
from string import ascii_letters, ascii_lowercase, digits
from tempfile import NamedTemporaryFile
from typing import Callable

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline, make_union
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from ai.model_loader import MANIFEST_NAME, MODEL_DIR
from ai.password_features import characteristics, common_examples
from ai.password_model import MODEL_NAME, weak_password_hint
from crypto.hashing import sha256_file

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
METRICS_PATH = ROOT / "docs" / "metrics" / "password_metrics.md"
LABELS = ("weak", "medium", "strong")
_BASELINE_LABELS = ("weak", "weak", "medium", "strong", "strong")
# Reuse the seed for reproducible synthetic data and validation splits.
SEED = 29
SYNTHETIC_ROUNDS = 450
NGRAM_LIMIT = 2000
_WORDS = (
    "anchor", "acorn", "beach", "blossom", "breeze", "bucket", "cactus", "carpet",
    "coral", "crown", "daisy", "dune", "falcon", "feather", "flute", "garden",
    "glacier", "honey", "island", "jacket", "jungle", "maple", "moon", "ocean",
    "peach", "planet", "pocket", "poppy", "rabbit", "river", "saffron", "sail",
    "silver", "spruce", "star", "sun", "teapot", "trail", "valley", "violet",
    "walnut", "wave", "whale", "wood",
)


def _read_examples(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        headers = {header.strip().lower(): header for header in reader.fieldnames or []}
        password_column = headers.get("password")
        strength_column = headers.get("strength") or headers.get("label")
        if password_column is None or strength_column is None:
            return {}
        numeric = dict(zip(("0", "1", "2"), LABELS))
        examples = {}
        for row in reader:
            password = row.get(password_column)
            label = (row.get(strength_column) or "").strip().lower()
            label = numeric.get(label, label)
            if password and label in LABELS:
                examples[password] = label
        return examples


def _synthetic_passwords() -> list[str]:
    rng = np.random.default_rng(SEED)
    examples = sorted(common_examples())
    alphabets = (ascii_lowercase, ascii_letters, ascii_letters + digits, ascii_letters + digits + "!$%#_@?")
    walks = ("qwertyuiop", "asdfghjkl", "zxcvbnm", digits, ascii_lowercase)
    for turn in range(SYNTHETIC_ROUNDS):
        alphabet = alphabets[turn % len(alphabets)]
        length = int(rng.integers(5, 30))
        examples.append("".join(rng.choice(list(alphabet), size=length)))
        count = int(rng.integers(1, 7))
        words = [str(word).title() for word in rng.choice(_WORDS, size=count, replace=False)]
        separator = str(rng.choice(("-", "_", ".", "")))
        examples.append(separator.join(words) + str(rng.integers(1, 999)) + str(rng.choice(("", "!"))))
        examples.append(words[0] + str(rng.integers(1970, 2030)))
        walk = str(rng.choice(walks))
        start = int(rng.integers(0, len(walk) - 3))
        examples.append(walk[start:start + int(rng.integers(4, 11))] + str(rng.integers(1, 99)))
        motif = "".join(rng.choice(list(alphabet), size=int(rng.integers(1, 4))))
        examples.append(motif * int(rng.integers(3, 9)))
    return list(dict.fromkeys(examples))


def _dataset(baseline: Callable[[str], str]) -> tuple[dict[str, str], str]:
    for path in sorted((DATA_DIR / "raw").glob("*.csv")):
        examples = _read_examples(path)
        if examples:
            return examples, f"Local labeled CSV `{path.relative_to(ROOT).as_posix()}`."
    return {password: baseline(password) for password in _synthetic_passwords()}, "Synthetic examples labeled by zxcvbn."


def _pipeline(classifier: LogisticRegression | RandomForestClassifier) -> Pipeline:
    numeric = make_pipeline(FunctionTransformer(characteristics, validate=False), StandardScaler())
    ngrams = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), lowercase=False, max_features=NGRAM_LIMIT)
    return make_pipeline(make_union(numeric, ngrams), classifier)


def _predictions(model: Pipeline, passwords: list[str]) -> list[str]:
    predictions = model.predict(passwords)
    return [
        "weak" if weak_password_hint(password) is not None else str(label)
        for password, label in zip(passwords, predictions)
    ]


def _choose_model(examples: dict[str, str]) -> tuple[Pipeline, list[str], list[str], dict[str, float]]:
    train, test, train_labels, test_labels = train_test_split(
        list(examples), list(examples.values()), test_size=0.2, random_state=SEED, stratify=list(examples.values()),
    )
    fit, validation, fit_labels, validation_labels = train_test_split(
        train, train_labels, test_size=0.25, random_state=SEED, stratify=train_labels,
    )
    candidates = {
        "Logistic Regression": _pipeline(LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED)),
        "Random Forest": _pipeline(RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=SEED)),
    }
    scores = {}
    for name, candidate in candidates.items():
        candidate.fit(fit, fit_labels)
        scores[name] = f1_score(validation_labels, _predictions(candidate, validation), labels=LABELS, average="macro")
    winner = candidates[max(scores, key=scores.__getitem__)]
    winner.fit(train, train_labels)
    return winner, test, test_labels, scores


def _report(
    model: Pipeline, test: list[str], labels: list[str], review: dict[str, str],
    baseline: Callable[[str], str], source: str, scores: dict[str, float],
) -> str:
    predicted = _predictions(model, test)
    baseline_matches = []
    for password, label in zip(test, predicted):
        try:
            baseline_matches.append(label == baseline(password))
        except ValueError:
            # zxcvbn limits the input length. Keep those examples in model evaluation.
            continue
    lines = ["# Password strength evaluation", "", source, ""]
    lines.extend(f"- {name} validation macro-F1 {score:.4f}" for name, score in scores.items())
    lines.extend([
        f"- Selected {max(scores, key=scores.__getitem__)}",
        f"- Test accuracy ({len(test)} examples) {accuracy_score(labels, predicted):.4f}",
        f"- Test macro-F1 {f1_score(labels, predicted, labels=LABELS, average='macro'):.4f}",
        f"- Proposed hand-label accuracy ({len(review)} examples) "
        f"{accuracy_score(list(review.values()), _predictions(model, list(review))):.4f}",
    ])
    if baseline_matches:
        lines.append(f"- zxcvbn agreement ({len(baseline_matches)} eligible test examples) "
                     f"{sum(baseline_matches) / len(baseline_matches):.4f}")
    else:
        lines.append("- No held-out examples were eligible for the zxcvbn comparison.")
    matrix = confusion_matrix(labels, predicted, labels=LABELS)
    lines.extend([
        "", "## Held-out per-class scores", "", "```text",
        classification_report(labels, predicted, labels=LABELS, digits=4, zero_division=0).rstrip(),
        "```", "", "## Confusion matrix", "",
        "| Actual / Predicted | Weak | Medium | Strong |", "| --- | ---: | ---: | ---: |",
    ])
    for label, row in zip(LABELS, matrix):
        lines.append(f"| {label} | " + " | ".join(str(value) for value in row) + " |")
    lines.extend([
        "", "When the source is synthetic, zxcvbn provides the training labels. Agreement measures how closely the "
        "classifier matches those labels. The proposed hand labels still require review.",
    ])
    return "\n".join(lines) + "\n"


def _save_model(model: Pipeline) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = MODEL_DIR / MANIFEST_NAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
    with NamedTemporaryFile(dir=MODEL_DIR, suffix=".tmp", delete=False) as file:
        staged_model = Path(file.name)
    try:
        joblib.dump(model, staged_model, compress=3)
        manifest[MODEL_NAME] = sha256_file(str(staged_model))
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=MODEL_DIR, delete=False) as file:
            staged_manifest = Path(file.name)
            json.dump(manifest, file, indent=2, sort_keys=True)
            file.write("\n")
        try:
            staged_model.replace(MODEL_DIR / MODEL_NAME)
            staged_manifest.replace(manifest_path)
        finally:
            staged_manifest.unlink(missing_ok=True)
    finally:
        staged_model.unlink(missing_ok=True)


def main() -> int:
    try:
        from zxcvbn import zxcvbn
    except ImportError:
        print("Password training requires zxcvbn from requirements.txt.")
        return 1

    def baseline(password: str) -> str:
        return _BASELINE_LABELS[zxcvbn(password)["score"]]

    examples, source = _dataset(baseline)
    review = _read_examples(DATA_DIR / "handlabeled_passwords.csv")
    review_keys = {password.casefold() for password in review}
    examples = {password: label for password, label in examples.items() if password.casefold() not in review_keys}
    try:
        model, test, labels, scores = _choose_model(examples)
    except ValueError:
        print("Training requires enough labeled examples of each password strength.")
        return 1
    report = _report(model, test, labels, review, baseline, source, scores)
    _save_model(model)
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
