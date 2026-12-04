"""Fit and evaluate the production sensitive-data classifier on Gretel synthetic PII + Faker templates.
Uses V2 contextual features from ai.detector_features and SGDClassifier(log_loss), keeping fusion threshold 0.60.
"""
import csv
import json
import random
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from ai.detector import ML_CONFIDENCE_THRESHOLD, MODEL_NAME, RISK_LEVELS, _fuse_levels, analyze_rules
from ai.detector_features import contextual_features
from ai.model_loader import MODEL_DIR
from training.make_detector_data import SEED, Example, make_splits
from training.model_artifacts import save_model

ROOT = Path(__file__).resolve().parents[1]
GRETEL_PATH = ROOT / "data" / "processed" / "pii_gretel_splits.jsonl"
REVIEW_PATH = ROOT / "data" / "handwritten_detector_test.csv"
METRICS_PATH = ROOT / "docs" / "metrics" / "detector_metrics.md"
# The evaluation specification requires at least this many examples per class.
MIN_REVIEW_PER_CLASS = 20
VAL_MAX_LOW = 2000
REFIT_MAX_LOW = 2500


@dataclass(frozen=True)
class Evaluation:
    labels: list[str]
    rules: list[str]
    ml: list[str]
    fused: list[str]


def read_review_set() -> list[Example]:
    rows = []
    with REVIEW_PATH.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            sentence = (row.get("text") or "").strip()
            label = (row.get("label") or "").strip().lower()
            if not sentence or label not in RISK_LEVELS:
                raise ValueError("Use a sentence and a Low, Medium or High label in each review row.")
            rows.append(Example(sentence, label, "drafted"))
    counts = Counter(row.label for row in rows)
    if any(counts[level] < MIN_REVIEW_PER_CLASS for level in RISK_LEVELS):
        raise ValueError(f"The detector review needs at least {MIN_REVIEW_PER_CLASS} examples per class.")
    return rows


def _pipeline() -> Pipeline:
    # Word + char_wb TF-IDF + 9 contextual features from ai.detector_features + SGDClassifier (V2 winner).
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=12000, sublinear_tf=True)),
        ("ctx", make_pipeline(FunctionTransformer(contextual_features, validate=False), StandardScaler(with_mean=False))),
    ])
    return make_pipeline(
        features,
        SGDClassifier(loss="log_loss", alpha=1e-4, max_iter=1000, class_weight="balanced", random_state=SEED),
    )


def _balance_gretel(rows: list[dict], max_low: int) -> list[dict]:
    rng = random.Random(SEED)
    lows = [row for row in rows if row["label"] == "low"]
    others = [row for row in rows if row["label"] != "low"]
    if len(lows) > max_low:
        lows = rng.sample(lows, max_low)
    combined = lows + others
    rng.shuffle(combined)
    return combined


def _evaluate_texts(model: Pipeline, texts: list[str], labels: list[str]) -> Evaluation:
    rules = [analyze_rules(text).level for text in texts]
    ml, fused = [], []
    for rule, scores in zip(rules, model.predict_proba(texts)):
        probabilities = {str(level): float(score) for level, score in zip(model.classes_, scores)}
        ml.append(max(probabilities, key=probabilities.__getitem__))
        fused.append(_fuse_levels(rule, probabilities))
    return Evaluation(labels, rules, ml, fused)


def _scores(labels: list[str], predictions: list[str]) -> tuple[float, float]:
    return (
        accuracy_score(labels, predictions),
        f1_score(labels, predictions, labels=RISK_LEVELS, average="macro", zero_division=0),
    )


def _no_pii_fpr(labels: list[str], predictions: list[str]) -> float:
    matrix = confusion_matrix(labels, predictions, labels=RISK_LEVELS)
    total_low = int(sum(matrix[0, :]))
    return float((matrix[0, 1] + matrix[0, 2]) / total_low) if total_low else 0.0


def _details(title: str, labels: list[str], predictions: list[str]) -> list[str]:
    accuracy, macro = _scores(labels, predictions)
    fpr = _no_pii_fpr(labels, predictions)
    matrix = confusion_matrix(labels, predictions, labels=RISK_LEVELS)
    lines = [
        f"### {title}", "",
        f"- Accuracy `{accuracy:.4f}`",
        f"- Macro-F1 `{macro:.4f}`",
        f"- `no_pii` (low) false-positive rate `{fpr:.4f}`", "",
        "~~~text",
        classification_report(labels, predictions, labels=RISK_LEVELS, digits=4, zero_division=0).rstrip(),
        "~~~", "", "| Actual / Predicted | Low | Medium | High |", "| --- | ---: | ---: | ---: |",
    ]
    for label, row in zip(RISK_LEVELS, matrix):
        lines.append(f"| {label} | " + " | ".join(str(value) for value in row) + " |")
    return lines + [""]


def _report(
    train_count: int,
    val_eval: Evaluation,
    gretel_test: Evaluation,
    faker_test: Evaluation,
    review: Evaluation,
    artifact_bytes: int,
    median_ms: float,
) -> str:
    val_acc, val_f1 = _scores(val_eval.labels, val_eval.fused)
    val_fpr = _no_pii_fpr(val_eval.labels, val_eval.fused)
    lines = [
        "# Sensitive-data detector evaluation", "",
        "Training data combines the English subset of `gretelai/synthetic_pii_finance_multilingual` (Apache 2.0, "
        "synthetic financial prose) with local Faker synthetic template families (`TRAIN_FAMILIES`).", "",
        "- Model: `Word TF-IDF (1,2) + Char-wb TF-IDF (3,5) + 9 contextual features + SGDClassifier(log_loss, balanced)`",
        f"- Fusion confidence threshold: `{ML_CONFIDENCE_THRESHOLD:.2f}`",
        f"- Runtime libraries: `scikit-learn {sklearn.__version__}`, `numpy {np.__version__}`, `joblib {joblib.__version__}`",
        f"- Artifact size: `{artifact_bytes:,}` bytes (`{artifact_bytes / (1024 * 1024):.2f} MB`)",
        f"- Single-snippet median latency (50 samples): `{median_ms:.2f} ms`",
        f"- Gretel validation (`{len(val_eval.labels):,}` snippets, fused): accuracy `{val_acc:.4f}`, macro-F1 `{val_f1:.4f}`, `no_pii` FPR `{val_fpr:.4f}`",
        f"- Refit training pool (balanced Gretel train+val + Faker train): `{train_count:,}` snippets",
        f"- Gretel held-out test: `{len(gretel_test.labels):,}` snippets",
        f"- Faker held-out families: `{len(faker_test.labels):,}` sentences",
        f"- Drafted review set (unreviewed): `{len(review.labels)}` sentences",
        "- External `eval80.xlsx`: not present on this machine (skipped).", "",
        "## Gretel held-out test set", "",
    ]
    lines.extend(_details("ML only", gretel_test.labels, gretel_test.ml))
    lines.extend(_details("Rules and ML fused", gretel_test.labels, gretel_test.fused))
    lines.extend(["## Held-out synthetic Faker template families", ""])
    lines.extend(_details("ML only", faker_test.labels, faker_test.ml))
    lines.extend(_details("Rules and ML fused", faker_test.labels, faker_test.fused))
    lines.extend(["## Drafted review set", ""])
    lines.extend(_details("ML only", review.labels, review.ml))
    lines.extend(_details("Rules and ML fused", review.labels, review.fused))
    lines.extend([
        "## Ablation on the drafted review set", "",
        f"ML only uses the most probable class. The fused system uses the ML result at confidence "
        f"{ML_CONFIDENCE_THRESHOLD:.2f} or higher and keeps the rule's minimum risk level.", "",
        "| System | Accuracy | Macro-F1 |", "| --- | ---: | ---: |",
    ])
    for title, predictions in (("Rules only", review.rules), ("ML only", review.ml), ("Fused", review.fused)):
        accuracy, macro = _scores(review.labels, predictions)
        lines.append(f"| {title} | {accuracy:.4f} | {macro:.4f} |")

    missed = [index for index, (label, rule) in enumerate(zip(review.labels, review.rules))
              if label == "high" and rule == "low"]
    ml_caught = sum(review.ml[index] == "high" for index in missed)
    fused_caught = sum(review.fused[index] == "high" for index in missed)
    lines.extend([
        "", f"Rules found no structured pattern in {len(missed)} High examples. ML only rated {ml_caught} "
        f"of these High, and fusion rated {fused_caught} High.", "",
    ])
    return "\n".join(lines)


def main() -> int:
    if not GRETEL_PATH.is_file():
        print(
            f"Prepared Gretel splits not found at {GRETEL_PATH.relative_to(ROOT).as_posix()}. "
            "Run `python -m training.fetch_gretel_local` and `python -m training.prepare_pii_dataset` first."
        )
        return 1
    try:
        review = read_review_set()
    except (OSError, ValueError) as error:
        if isinstance(error, OSError):
            print("Could not read the detector review CSV.")
        else:
            print(error)
        return 1

    gretel_rows = [json.loads(line) for line in GRETEL_PATH.read_text(encoding="utf-8").splitlines() if line]
    g_train = [row for row in gretel_rows if row["split"] == "train"]
    g_val = [row for row in gretel_rows if row["split"] == "val"]
    g_test = [row for row in gretel_rows if row["split"] == "test"]
    f_train, f_held_out = make_splits()

    # 1. Measure validation performance cleanly on Gretel val before refitting on train + val.
    g_tr_bal = _balance_gretel(g_train, max_low=VAL_MAX_LOW)
    val_model = _pipeline()
    val_model.fit(
        [row["text"] for row in g_tr_bal] + [row.text for row in f_train],
        [row["label"] for row in g_tr_bal] + [row.label for row in f_train],
    )
    val_eval = _evaluate_texts(val_model, [row["text"] for row in g_val], [row["label"] for row in g_val])

    # 2. Refit production model on balanced Gretel train + val + Faker TRAIN_FAMILIES.
    g_full_bal = _balance_gretel(g_train + g_val, max_low=REFIT_MAX_LOW)
    full_texts = [row["text"] for row in g_full_bal] + [row.text for row in f_train]
    full_labels = [row["label"] for row in g_full_bal] + [row.label for row in f_train]
    model = _pipeline()
    model.fit(full_texts, full_labels)

    try:
        save_model(model, MODEL_NAME)
    except RuntimeError as error:
        print(error)
        return 1

    artifact_bytes = (MODEL_DIR / MODEL_NAME).stat().st_size
    sample_times = []
    for row in g_test[:50]:
        start = time.perf_counter()
        model.predict_proba([row["text"]])
        sample_times.append((time.perf_counter() - start) * 1000.0)
    median_ms = sorted(sample_times)[len(sample_times) // 2]

    gretel_eval = _evaluate_texts(model, [row["text"] for row in g_test], [row["label"] for row in g_test])
    faker_eval = _evaluate_texts(model, [row.text for row in f_held_out], [row.label for row in f_held_out])
    review_eval = _evaluate_texts(model, [row.text for row in review], [row.label for row in review])

    report = _report(len(full_texts), val_eval, gretel_eval, faker_eval, review_eval, artifact_bytes, median_ms)
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
