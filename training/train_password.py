"""Train and evaluate a local password classifier.
Keep examples in memory and publish only the selected model and aggregate metrics.
"""
import csv
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from string import ascii_letters, ascii_lowercase, digits
from typing import Callable

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from ai.model_loader import MODEL_DIR
from ai.password_features import _LEET, common_examples, extended_characteristics
from ai.password_model import MODEL_NAME, weak_password_hint
from training.model_artifacts import save_model

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
PWLDS_PATH = DATA_DIR / "processed" / "pwlds_sample_100k.csv"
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


_FIVE_CLASS_MAP = {"0": "weak", "1": "weak", "2": "medium", "3": "strong", "4": "strong"}
_THREE_CLASS_MAP = {"0": "weak", "1": "medium", "2": "strong"}


@dataclass(frozen=True)
class PasswordRecord:
    password: str
    label: str
    original_level: int | None = None


def _normalized_group(password: str) -> str:
    return password.casefold().translate(_LEET)


def _read_records(path: Path) -> list[PasswordRecord]:
    with path.open(encoding="utf-8-sig", newline="", errors="replace") as file:
        reader = csv.reader(file)
        header = next(reader, None)
        if not header:
            return []
        headers = {col.strip().lower(): idx for idx, col in enumerate(header)}
        pw_idx = headers.get("password")
        strength_idx = headers.get("strength_level")
        use_five_class = strength_idx is not None
        if strength_idx is None:
            strength_idx = headers.get("strength")
            if strength_idx is None:
                strength_idx = headers.get("label")
        orig_idx = headers.get("original_strength_level")
        if pw_idx is None or strength_idx is None:
            return []

        raw_rows: list[tuple[str, str, int | None]] = []
        width = len(header)
        for row in reader:
            if len(row) != width:
                continue
            password = row[pw_idx]
            raw_label = row[strength_idx].strip().lower()
            if not password or not password.strip() or not raw_label:
                continue
            orig_level: int | None = None
            if orig_idx is not None:
                try:
                    orig_level = int(row[orig_idx].strip())
                except ValueError:
                    orig_level = None
            elif use_five_class:
                try:
                    orig_level = int(raw_label)
                except ValueError:
                    orig_level = None
            if raw_label in ("3", "4"):
                use_five_class = True
            raw_rows.append((password, raw_label, orig_level))

    numeric_map = _FIVE_CLASS_MAP if use_five_class else _THREE_CLASS_MAP
    records: list[PasswordRecord] = []
    seen_folded: set[str] = set()
    for password, raw_label, orig_level in raw_rows:
        label = numeric_map.get(raw_label, raw_label)
        if label not in LABELS:
            continue
        folded = password.casefold()
        if folded in seen_folded:
            continue
        seen_folded.add(folded)
        records.append(PasswordRecord(password, label, orig_level))
    return records


def _read_examples(path: Path) -> dict[str, str]:
    return {record.password: record.label for record in _read_records(path)}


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


def _dataset(baseline: Callable[[str], str]) -> tuple[list[PasswordRecord], str]:
    for folder, note in ((DATA_DIR / "processed", "Prepared dataset"), (DATA_DIR / "raw", "Local labeled CSV")):
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob("*.csv")):
            records = _read_records(path)
            if records:
                return records, f"{note} `{path.relative_to(ROOT).as_posix()}`."
    synthetic = [PasswordRecord(password, baseline(password)) for password in _synthetic_passwords()]
    return synthetic, "Synthetic examples labeled by zxcvbn."


def _pipeline() -> Pipeline:
    # 16 structural features from ai.password_features + HistGradientBoosting (V2 winner).
    return make_pipeline(
        FunctionTransformer(extended_characteristics, validate=False),
        StandardScaler(),
        HistGradientBoostingClassifier(
            max_iter=200, max_depth=8, min_samples_leaf=20, class_weight="balanced", random_state=SEED,
        ),
    )


def _predictions(model: Pipeline, passwords: list[str]) -> list[str]:
    predictions = model.predict(passwords)
    return [
        "weak" if weak_password_hint(password) is not None else str(label)
        for password, label in zip(passwords, predictions)
    ]


def _exclude_review(records: list[PasswordRecord], review: dict[str, str]) -> list[PasswordRecord]:
    review_folded = {password.casefold() for password in review}
    review_norm = {_normalized_group(password) for password in review}
    return [
        record for record in records
        if record.password.casefold() not in review_folded
        and _normalized_group(record.password) not in review_norm
    ]


def _split_records(
    records: list[PasswordRecord],
) -> tuple[list[PasswordRecord], list[PasswordRecord], list[PasswordRecord]]:
    passwords = [record.password for record in records]
    labels = [record.label for record in records]
    groups = [_normalized_group(password) for password in passwords]
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    train_idx, test_idx = next(outer.split(passwords, labels, groups))
    train_records = [records[i] for i in train_idx]
    test_records = [records[i] for i in test_idx]

    train_passwords = [record.password for record in train_records]
    train_labels = [record.label for record in train_records]
    train_groups = [_normalized_group(password) for password in train_passwords]
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED)
    fit_idx, val_idx = next(inner.split(train_passwords, train_labels, train_groups))
    fit_records = [train_records[i] for i in fit_idx]
    val_records = [train_records[i] for i in val_idx]
    return fit_records, val_records, test_records


def _train_final_model(
    records: list[PasswordRecord],
) -> tuple[Pipeline, list[PasswordRecord], list[PasswordRecord], dict[str, float]]:
    fit_records, val_records, test_records = _split_records(records)
    train_records = fit_records + val_records
    fit = [r.password for r in fit_records]
    fit_labels = [r.label for r in fit_records]
    validation = [r.password for r in val_records]
    validation_labels = [r.label for r in val_records]
    train = [r.password for r in train_records]
    train_labels = [r.label for r in train_records]

    val_model = _pipeline()
    val_model.fit(fit, fit_labels)
    fit_f1 = f1_score(fit_labels, _predictions(val_model, fit), labels=LABELS, average="macro")
    val_pred = _predictions(val_model, validation)
    val_acc = accuracy_score(validation_labels, val_pred)
    val_f1 = f1_score(validation_labels, val_pred, labels=LABELS, average="macro")

    final_model = _pipeline()
    final_model.fit(train, train_labels)
    stats = {
        "fit_f1": float(fit_f1),
        "val_acc": float(val_acc),
        "val_f1": float(val_f1),
        "train_val_gap": float(fit_f1 - val_f1),
        "fit_count": float(len(fit_records)),
        "val_count": float(len(val_records)),
    }
    return final_model, train_records, test_records, stats


def _report(
    model: Pipeline, train_records: list[PasswordRecord], test_records: list[PasswordRecord],
    review: dict[str, str], baseline: Callable[[str], str], source: str, stats: dict[str, float],
    artifact_bytes: int, median_ms: float,
) -> str:
    test = [record.password for record in test_records]
    labels = [record.label for record in test_records]
    predicted = _predictions(model, test)
    baseline_matches = []
    for password, label in zip(test, predicted):
        try:
            baseline_matches.append(label == baseline(password))
        except ValueError:
            # zxcvbn limits the input length. Keep those examples in model evaluation.
            continue
    rev_pred = _predictions(model, list(review))
    rev_labels = list(review.values())
    lines = [
        "# Password strength evaluation", "",
        source, "",
        "- Model: `Struct (16 features) + HistGradientBoostingClassifier` (`max_iter=200, max_depth=8, min_samples_leaf=20, class_weight='balanced'`)",
        f"- Runtime libraries: `scikit-learn {sklearn.__version__}`, `numpy {np.__version__}`, `joblib {joblib.__version__}`",
        f"- Artifact size: `{artifact_bytes:,}` bytes (`{artifact_bytes / (1024 * 1024):.2f} MB`)",
        f"- Single-password median latency (50 samples): `{median_ms:.2f} ms`",
        f"- Validation split (`{int(stats['val_count']):,}` examples): accuracy `{stats['val_acc']:.4f}`, macro-F1 `{stats['val_f1']:.4f}` (fit macro-F1 `{stats['fit_f1']:.4f}`, train-val gap `{stats['train_val_gap']:+.4f}`)",
        f"- Refit train+validation examples: `{len(train_records):,}`",
        f"- Held-out test accuracy (`{len(test):,}` examples): `{accuracy_score(labels, predicted):.4f}`",
        f"- Held-out test macro-F1: `{f1_score(labels, predicted, labels=LABELS, average='macro'):.4f}`",
        f"- Proposed hand-label accuracy (`{len(review)}` unreviewed examples): `{accuracy_score(rev_labels, rev_pred):.4f}` (macro-F1 `{f1_score(rev_labels, rev_pred, labels=LABELS, average='macro'):.4f}`)",
    ]
    orig_counts = Counter(r.original_level for r in train_records + test_records if r.original_level is not None)
    if orig_counts:
        summary = ", ".join(f"{lvl}: {orig_counts[lvl]}" for lvl in sorted(orig_counts))
        lines.append(f"- Original 5-class counts ({summary})")
    if baseline_matches:
        lines.append(f"- zxcvbn agreement ({len(baseline_matches):,} eligible test examples, heuristic only): "
                     f"`{sum(baseline_matches) / len(baseline_matches):.4f}`")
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
        "", "PWLDS v1.2 (Infinitode Pty Ltd, 2024, CC BY 4.0) is synthetically generated and contains no real user passwords. "
        "The proposed hand labels in `data/handlabeled_passwords.csv` still require student review.",
    ])
    return "\n".join(lines) + "\n"


def main() -> int:
    try:
        from zxcvbn import zxcvbn
    except ImportError:
        print("Password training requires zxcvbn from requirements.txt.")
        return 1

    if not PWLDS_PATH.is_file():
        print(
            f"Prepared PWLDS dataset not found at {PWLDS_PATH.relative_to(ROOT).as_posix()}. "
            "Run `python -m training.prepare_pwlds` first."
        )
        return 1

    def baseline(password: str) -> str:
        return _BASELINE_LABELS[zxcvbn(password)["score"]]

    records = _read_records(PWLDS_PATH)
    source = (
        f"Prepared published dataset `{PWLDS_PATH.relative_to(ROOT).as_posix()}` "
        "(PWLDS v1.2, Infinitode Pty Ltd, CC BY 4.0, synthetic passwords)."
    )
    review = _read_examples(DATA_DIR / "handlabeled_passwords.csv")
    records = _exclude_review(records, review)
    try:
        model, train_records, test_records, stats = _train_final_model(records)
    except ValueError:
        print("Training requires enough labeled examples of each password strength.")
        return 1
    try:
        save_model(model, MODEL_NAME)
    except RuntimeError as error:
        print(error)
        return 1

    artifact_bytes = (MODEL_DIR / MODEL_NAME).stat().st_size
    sample_times = []
    for record in test_records[:50]:
        start = time.perf_counter()
        _predictions(model, [record.password])
        sample_times.append((time.perf_counter() - start) * 1000.0)
    median_ms = sorted(sample_times)[len(sample_times) // 2]

    report = _report(
        model, train_records, test_records, review, baseline, source, stats, artifact_bytes, median_ms,
    )
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
