"""Fit and evaluate the synthetic-data sensitivity classifier offline.
Use the same rule and fusion functions as the application for the ablation.
"""
import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline, make_pipeline

from ai.detector import ML_CONFIDENCE_THRESHOLD, MODEL_NAME, RISK_LEVELS, _fuse_levels, analyze_rules
from training.make_detector_data import SEED, Example, make_splits
from training.model_artifacts import save_model

ROOT = Path(__file__).resolve().parents[1]
REVIEW_PATH = ROOT / "data" / "handwritten_detector_test.csv"
METRICS_PATH = ROOT / "docs" / "metrics" / "detector_metrics.md"
# The evaluation specification requires at least this many examples per class.
MIN_REVIEW_PER_CLASS = 20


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


def _evaluate(model: Pipeline, rows: list[Example]) -> Evaluation:
    labels = [row.label for row in rows]
    rules = [analyze_rules(row.text).level for row in rows]
    ml, fused = [], []
    for rule, scores in zip(rules, model.predict_proba([row.text for row in rows])):
        probabilities = {str(level): float(score) for level, score in zip(model.classes_, scores)}
        ml.append(max(probabilities, key=probabilities.__getitem__))
        fused.append(_fuse_levels(rule, probabilities))
    return Evaluation(labels, rules, ml, fused)


def _scores(labels: list[str], predictions: list[str]) -> tuple[float, float]:
    return (
        accuracy_score(labels, predictions),
        f1_score(labels, predictions, labels=RISK_LEVELS, average="macro", zero_division=0),
    )


def _details(title: str, labels: list[str], predictions: list[str]) -> list[str]:
    accuracy, macro = _scores(labels, predictions)
    matrix = confusion_matrix(labels, predictions, labels=RISK_LEVELS)
    lines = [
        f"### {title}", "", f"- Accuracy {accuracy:.4f}", f"- Macro-F1 {macro:.4f}", "", "~~~text",
        classification_report(labels, predictions, labels=RISK_LEVELS, digits=4, zero_division=0).rstrip(),
        "~~~", "", "| Actual / Predicted | Low | Medium | High |", "| --- | ---: | ---: | ---: |",
    ]
    for label, row in zip(RISK_LEVELS, matrix):
        lines.append(f"| {label} | " + " | ".join(str(value) for value in row) + " |")
    return lines + [""]


def _report(train: list[Example], held_out: list[Example], test: Evaluation, review: Evaluation) -> str:
    lines = [
        "# Sensitive-data detector evaluation", "",
        "Training data and the held-out template set are **synthetic**, generated locally with Faker. "
        "The evaluation uses template families excluded from training.",
        "",
        f"- Training examples {len(train)} from {len({row.family for row in train})} families",
        f"- Held-out examples {len(held_out)} from {len({row.family for row in held_out})} families",
        f"- Drafted evaluation examples {len(review.labels)}",
        "",
        "The drafted sentences were written by the agent in different styles from the templates. They need student "
        "review. These results describe the two local sets and depend on their vocabulary and labels.", "",
        "## Held-out synthetic template families", "",
    ]
    lines.extend(_details("ML only", test.labels, test.ml))
    lines.extend(_details("Rules and ML fused", test.labels, test.fused))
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
    try:
        review = read_review_set()
    except (OSError, ValueError) as error:
        if isinstance(error, OSError):
            print("Could not read the detector review CSV.")
        else:
            print(error)
        return 1

    train, held_out = make_splits()
    model = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True),
        # LBFGS fits the multinomial loss when there are three classes.
        LogisticRegression(solver="lbfgs", max_iter=1000, random_state=SEED),
    )
    model.fit([row.text for row in train], [row.label for row in train])
    report = _report(train, held_out, _evaluate(model, held_out), _evaluate(model, review))
    try:
        save_model(model, MODEL_NAME)
    except RuntimeError as error:
        print(error)
        return 1
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(report, encoding="utf-8")
    print(report, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
